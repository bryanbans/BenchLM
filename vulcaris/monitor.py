"""Live resource and inference monitoring.

A background sampler records CPU, memory, GPU and engine state while someone is
watching, then stops. Every value is a physical reading from this PC. A sensor
that cannot be read reports ``None`` with a reason instead of an estimate.

Windows sources (no extra packages):
- PDH performance counters: CPU load, per-adapter dedicated/shared GPU memory,
  per-engine GPU utilization and per-process GPU memory for the engine.
- NVML (``nvml.dll`` from the NVIDIA driver): load, VRAM, temperature and power.
- Kernel32/psapi: physical memory, commit charge, engine working set and CPU time.
- llama-server ``/slots``: context in use, prompt progress and decoding state.
"""
from __future__ import annotations

from collections import deque
import ctypes
import json
import os
import re
import threading
import time
import urllib.request

GIB = 2**30
WINDOWS = os.name == "nt"

# Warning thresholds. Kept here so tests and documentation share one source.
VRAM_FULL_PCT = 95.0
RAM_LOW_PCT = 10.0
RAM_LOW_GIB = 2.0
COMMIT_HIGH_PCT = 90.0
GPU_HOT_C = 85.0
POWER_CAP_PCT = 97.0
CONTEXT_FULL_PCT = 90.0
CPU_BUSY_PCT = 95.0
# CUDA keeps some pinned host memory for staging. Above this, the driver is
# very likely paging model data through system memory.
ENGINE_SHARED_GIB = 1.0


def _round(value, digits=2):
    return None if value is None else round(value, digits)


class _Pdh:
    """Wildcard PDH counters, read as name/value arrays."""

    PATHS = {
        "cpu": r"\Processor(_Total)\% Processor Time",
        "dedicated": r"\GPU Adapter Memory(*)\Dedicated Usage",
        "shared": r"\GPU Adapter Memory(*)\Shared Usage",
        "engine": r"\GPU Engine(*)\Utilization Percentage",
        "proc_dedicated": r"\GPU Process Memory(*)\Dedicated Usage",
        "proc_shared": r"\GPU Process Memory(*)\Shared Usage",
    }

    def __init__(self):
        from ctypes import wintypes

        class Value(ctypes.Structure):
            _fields_ = [("CStatus", wintypes.DWORD), ("value", ctypes.c_double)]

        class Item(ctypes.Structure):
            _fields_ = [("szName", wintypes.LPWSTR), ("FmtValue", Value)]

        self._item = Item
        self._dword = wintypes.DWORD
        self.dll = ctypes.WinDLL("pdh.dll")
        self.query = ctypes.c_void_p()
        if self.dll.PdhOpenQueryW(None, None, ctypes.byref(self.query)):
            raise OSError("PdhOpenQuery failed")
        self.counters = {}
        for key, path in self.PATHS.items():
            handle = ctypes.c_void_p()
            if self.dll.PdhAddEnglishCounterW(self.query, path, None, ctypes.byref(handle)) == 0:
                self.counters[key] = handle
        if not self.counters:
            raise OSError("No performance counters available")
        self.dll.PdhCollectQueryData(self.query)  # rate counters need a baseline

    def collect(self) -> dict[str, dict[str, float]]:
        if self.dll.PdhCollectQueryData(self.query):
            return {}
        result = {}
        flags = 0x200 | 0x8000  # PDH_FMT_DOUBLE | PDH_FMT_NOCAP100
        for key, handle in self.counters.items():
            size, count = self._dword(0), self._dword(0)
            self.dll.PdhGetFormattedCounterArrayW(handle, flags, ctypes.byref(size), ctypes.byref(count), None)
            if not size.value:
                continue
            buffer = (ctypes.c_byte * size.value)()
            if self.dll.PdhGetFormattedCounterArrayW(handle, flags, ctypes.byref(size), ctypes.byref(count), buffer):
                continue
            items = ctypes.cast(buffer, ctypes.POINTER(self._item))
            values = {}
            for i in range(count.value):
                if items[i].FmtValue.CStatus in (0, 1):  # valid or new data
                    values[items[i].szName] = values.get(items[i].szName, 0.0) + items[i].FmtValue.value
            result[key] = values
        return result

    def close(self):
        self.dll.PdhCloseQuery(self.query)


class _Nvml:
    def __init__(self):
        class Util(ctypes.Structure):
            _fields_ = [("gpu", ctypes.c_uint), ("memory", ctypes.c_uint)]

        class Mem(ctypes.Structure):
            _fields_ = [("total", ctypes.c_ulonglong), ("free", ctypes.c_ulonglong), ("used", ctypes.c_ulonglong)]

        self._util, self._mem = Util, Mem
        self.dll = ctypes.WinDLL("nvml.dll") if WINDOWS else ctypes.CDLL("libnvidia-ml.so.1")
        if self.dll.nvmlInit_v2():
            raise OSError("NVML initialization failed")
        count = ctypes.c_uint()
        if self.dll.nvmlDeviceGetCount_v2(ctypes.byref(count)):
            raise OSError("NVML device count unavailable")
        self.devices = []
        for index in range(count.value):
            handle = ctypes.c_void_p()
            if self.dll.nvmlDeviceGetHandleByIndex_v2(index, ctypes.byref(handle)) == 0:
                name = ctypes.create_string_buffer(96)
                self.dll.nvmlDeviceGetName(handle, name, 96)
                self.devices.append((index, handle, name.value.decode(errors="replace")))

    def sample(self) -> list[dict]:
        rows = []
        for index, handle, name in self.devices:
            util, mem = self._util(), self._mem()
            temp, power, limit = ctypes.c_uint(), ctypes.c_uint(), ctypes.c_uint()
            ok_util = self.dll.nvmlDeviceGetUtilizationRates(handle, ctypes.byref(util)) == 0
            ok_mem = self.dll.nvmlDeviceGetMemoryInfo(handle, ctypes.byref(mem)) == 0
            ok_temp = self.dll.nvmlDeviceGetTemperature(handle, 0, ctypes.byref(temp)) == 0
            ok_power = self.dll.nvmlDeviceGetPowerUsage(handle, ctypes.byref(power)) == 0
            ok_limit = self.dll.nvmlDeviceGetEnforcedPowerLimit(handle, ctypes.byref(limit)) == 0
            rows.append({
                "index": index,
                "name": name,
                "source": "nvml",
                "utilization_pct": float(util.gpu) if ok_util else None,
                "dedicated_used_gib": _round(mem.used / GIB) if ok_mem else None,
                "dedicated_total_gib": _round(mem.total / GIB) if ok_mem else None,
                "temperature_c": float(temp.value) if ok_temp else None,
                "power_w": _round(power.value / 1000, 1) if ok_power else None,
                "power_limit_w": _round(limit.value / 1000, 1) if ok_limit and limit.value else None,
            })
        return rows

    def close(self):
        self.dll.nvmlShutdown()


_LUID = re.compile(r"luid_(0x[0-9a-fA-F]+_0x[0-9a-fA-F]+)_phys_(\d+)")
_ENGINE = re.compile(r"pid_(\d+)_luid_(0x[0-9a-fA-F]+_0x[0-9a-fA-F]+)_phys_(\d+)_eng_(\d+)_engtype_(.*)$")


def pdh_adapters(counters: dict[str, dict[str, float]]) -> dict[str, dict]:
    """Group PDH GPU counters by adapter LUID."""
    adapters: dict[str, dict] = {}

    def adapter(luid):
        return adapters.setdefault(luid, {"luid": luid, "dedicated_gib": None, "shared_gib": None,
                                          "utilization_pct": None})

    for key, field in (("dedicated", "dedicated_gib"), ("shared", "shared_gib")):
        for name, value in counters.get(key, {}).items():
            if match := _LUID.search(name):
                row = adapter(match.group(1))
                row[field] = round((row[field] or 0) + value / GIB, 3)
    engines: dict[tuple, float] = {}
    for name, value in counters.get("engine", {}).items():
        if match := _ENGINE.search(name):
            key = (match.group(2), match.group(5))  # adapter, engine type
            engines[key] = engines.get(key, 0.0) + value
    for (luid, _kind), value in engines.items():
        row = adapter(luid)
        row["utilization_pct"] = round(min(100.0, max(row["utilization_pct"] or 0.0, value)), 1)
    # Software adapters report no memory at all.
    return {k: v for k, v in adapters.items() if (v["dedicated_gib"] or 0) + (v["shared_gib"] or 0) > 0.001}


def process_gpu_memory(counters: dict[str, dict[str, float]], pid: int) -> dict:
    prefix = f"pid_{pid}_"
    result = {}
    for key, field in (("proc_dedicated", "dedicated_gib"), ("proc_shared", "shared_gib")):
        values = counters.get(key)
        if values is None:
            result[field] = None
            continue
        result[field] = round(sum(v for n, v in values.items() if n.startswith(prefix)) / GIB, 3)
    return result


def _memory_status():
    class Status(ctypes.Structure):
        _fields_ = [("dwLength", ctypes.c_ulong), ("dwMemoryLoad", ctypes.c_ulong),
                    ("ullTotalPhys", ctypes.c_ulonglong), ("ullAvailPhys", ctypes.c_ulonglong),
                    ("ullTotalPageFile", ctypes.c_ulonglong), ("ullAvailPageFile", ctypes.c_ulonglong),
                    ("ullTotalVirtual", ctypes.c_ulonglong), ("ullAvailVirtual", ctypes.c_ulonglong),
                    ("ullAvailExtendedVirtual", ctypes.c_ulonglong)]

    stat = Status()
    stat.dwLength = ctypes.sizeof(Status)
    if not ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(stat)):
        return None
    return {
        "ram_total_gib": _round(stat.ullTotalPhys / GIB),
        "ram_used_gib": _round((stat.ullTotalPhys - stat.ullAvailPhys) / GIB),
        "ram_available_gib": _round(stat.ullAvailPhys / GIB),
        "commit_limit_gib": _round(stat.ullTotalPageFile / GIB),
        "commit_used_gib": _round((stat.ullTotalPageFile - stat.ullAvailPageFile) / GIB),
    }


def _process_usage(handle) -> dict | None:
    """Working set, private bytes and total CPU seconds for one process handle."""
    class Counters(ctypes.Structure):
        _fields_ = [("cb", ctypes.c_ulong), ("PageFaultCount", ctypes.c_ulong),
                    ("PeakWorkingSetSize", ctypes.c_size_t), ("WorkingSetSize", ctypes.c_size_t),
                    ("QuotaPeakPagedPoolUsage", ctypes.c_size_t), ("QuotaPagedPoolUsage", ctypes.c_size_t),
                    ("QuotaPeakNonPagedPoolUsage", ctypes.c_size_t), ("QuotaNonPagedPoolUsage", ctypes.c_size_t),
                    ("PagefileUsage", ctypes.c_size_t), ("PeakPagefileUsage", ctypes.c_size_t),
                    ("PrivateUsage", ctypes.c_size_t)]

    counters = Counters()
    counters.cb = ctypes.sizeof(Counters)
    times = [ctypes.c_ulonglong() for _ in range(4)]
    kernel32 = ctypes.windll.kernel32
    kernel32.K32GetProcessMemoryInfo.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_ulong]
    kernel32.GetProcessTimes.argtypes = [ctypes.c_void_p] + [ctypes.c_void_p] * 4
    if not kernel32.K32GetProcessMemoryInfo(handle, ctypes.byref(counters), counters.cb):
        return None
    cpu = None
    if kernel32.GetProcessTimes(handle, *(ctypes.byref(t) for t in times)):
        cpu = (times[2].value + times[3].value) / 1e7
    return {"working_set_gib": _round(counters.WorkingSetSize / GIB),
            "private_gib": _round(counters.PrivateUsage / GIB), "cpu_seconds": cpu}


def slot_state(slots) -> dict | None:
    """Summarize llama-server /slots. Context counts include generated tokens."""
    if not isinstance(slots, list) or not slots:
        return None
    rows = []
    for slot in slots:
        if not isinstance(slot, dict):
            continue
        n_ctx = slot.get("n_ctx")
        tokens = slot.get("n_prompt_tokens")
        processing = bool(slot.get("is_processing"))
        decoded = next((t.get("n_decoded") for t in slot.get("next_token") or [] if isinstance(t, dict)), None)
        phase = "idle"
        if processing:
            phase = "generating" if decoded else "prompt"
        rows.append({
            "id": slot.get("id"),
            "phase": phase,
            "context_tokens": tokens if type(tokens) is int and tokens >= 0 else None,
            "context_limit": n_ctx if type(n_ctx) is int and n_ctx > 0 else None,
            "prompt_tokens_processed": slot.get("n_prompt_tokens_processed") if processing else None,
            "prompt_tokens_cached": slot.get("n_prompt_tokens_cache"),
            "decoded_tokens": decoded if processing else None,
        })
    # Each slot has its own context window. Report the fullest one, which fills first.
    sized = [r for r in rows if r["context_tokens"] is not None and r["context_limit"]]
    fullest = max(sized, key=lambda r: r["context_tokens"] / r["context_limit"], default=None)
    limits = [r["context_limit"] for r in rows if r["context_limit"]]
    return {
        "slots": rows,
        "processing": sum(r["phase"] != "idle" for r in rows),
        "context_tokens": fullest["context_tokens"] if fullest else None,
        "context_limit": fullest["context_limit"] if fullest else (limits[0] if limits else None),
        "context_slot": fullest["id"] if fullest and len(rows) > 1 else None,
    }


def match_adapters(gpus: list[dict], adapters: dict[str, dict], names: list[str]) -> list[dict]:
    """Attach Windows shared-memory readings to NVML devices, then list other adapters.

    NVML and PDH identify devices differently. A device is matched to the adapter
    whose dedicated usage is closest to its own, within 0.5 GiB plus 5%.
    """
    remaining = dict(adapters)
    for gpu in gpus:
        used = gpu.get("dedicated_used_gib")
        best = None
        if used is not None:
            for luid, row in remaining.items():
                if row["dedicated_gib"] is None:
                    continue
                gap = abs(row["dedicated_gib"] - used)
                if gap <= 0.5 + used * 0.05 and (best is None or gap < best[0]):
                    best = (gap, luid)
        if best:
            row = remaining.pop(best[1])
            gpu["shared_used_gib"] = _round(row["shared_gib"])
            gpu["luid"] = best[1]
        else:
            gpu.setdefault("shared_used_gib", None)
    others = [r for r in remaining.values() if (r["dedicated_gib"] or 0) >= 0.01 or (r["shared_gib"] or 0) >= 0.05]
    unnamed = [n for n in names if not any(n == g["name"] for g in gpus)]
    for i, row in enumerate(others):
        gpus.append({
            "index": len(gpus),
            "name": unnamed[i] if len(unnamed) == len(others) else None,
            "source": "windows",
            "utilization_pct": row["utilization_pct"],
            "dedicated_used_gib": _round(row["dedicated_gib"]),
            "dedicated_total_gib": None,
            "shared_used_gib": _round(row["shared_gib"]),
            "temperature_c": None,
            "power_w": None,
            "power_limit_w": None,
            "luid": row["luid"],
        })
    return gpus


def warnings_for(history: list[dict], gpu_profile: list) -> list[dict]:
    """Actionable warnings from recent samples. Sustained checks need repeated readings."""
    if not history:
        return []
    now = history[-1]
    out = []

    def add(code, severity, title, action):
        out.append({"code": code, "severity": severity, "title": title, "action": action})

    integrated = {g.name for g in gpu_profile if getattr(g, "shared_memory", False)}
    for gpu in now.get("gpus", []):
        used, total = gpu.get("dedicated_used_gib"), gpu.get("dedicated_total_gib")
        label = gpu.get("name") or "GPU"
        if used is not None and total and gpu.get("name") not in integrated and used / total * 100 >= VRAM_FULL_PCT:
            add("vram_full", "critical", f"{label} memory is {used / total * 100:.0f}% full",
                "Windows may move model data into much slower shared memory, which can slow prompts several times. "
                "Close other GPU apps, then restart the model, lower the context length or choose a smaller model.")
        temp = gpu.get("temperature_c")
        if temp is not None and temp >= GPU_HOT_C:
            add("gpu_hot", "warning", f"{label} is at {temp:.0f} °C",
                "Check cooling and airflow. The GPU may reduce its clock speed to protect itself.")
        power, limit = gpu.get("power_w"), gpu.get("power_limit_w")
        recent = [g for s in history[-3:] for g in s.get("gpus", []) if g.get("index") == gpu.get("index")]
        if power is not None and limit and len(recent) >= 3 and all(
                (g.get("power_w") or 0) >= limit * POWER_CAP_PCT / 100 for g in recent):
            add("power_cap", "info", f"{label} is running at its {limit:.0f} W power limit",
                "Speed is capped by power. This is normal under sustained load on many laptops and small PCs.")
    engine = now.get("engine") or {}
    shared = (engine.get("gpu_memory") or {}).get("shared_gib")
    pinned = engine.get("pinned_gib") or 0.0
    discrete = any(g.get("source") == "nvml" or (g.get("dedicated_total_gib") or 0) > 0 for g in now.get("gpus", []))
    if shared is not None and shared - pinned >= ENGINE_SHARED_GIB and discrete and not integrated:
        add("engine_shared_memory", "warning",
            (f"The engine is using {shared - pinned:.1f} GiB more shared GPU memory than its {pinned:.1f} GiB of "
             "experts copied into RAM" if pinned else f"The engine is using {shared:.1f} GiB of shared GPU memory"),
            "Model data that spills into system memory runs much slower than VRAM. Lower the context or GPU "
            "layers. On NVIDIA, set CUDA System Fallback Policy to Prefer No Sysmem Fallback for llama-server.")
    memory = now.get("memory") or {}
    total, avail = memory.get("ram_total_gib"), memory.get("ram_available_gib")
    if total and avail is not None and (avail / total * 100 < RAM_LOW_PCT or avail < RAM_LOW_GIB):
        add("ram_low", "warning", f"Only {avail:.1f} GiB of system memory is available",
            "Windows may page to disk and slow everything down. Close other apps or use a smaller model.")
    limit, commit = memory.get("commit_limit_gib"), memory.get("commit_used_gib")
    if limit and commit is not None and commit / limit * 100 >= COMMIT_HIGH_PCT:
        add("commit_high", "critical", f"Committed memory is {commit / limit * 100:.0f}% of the Windows limit",
            "New allocations may fail. Close apps or increase the page file before loading a larger model.")
    ctx = now.get("context") or {}
    if ctx.get("context_tokens") is not None and ctx.get("context_limit"):
        pct = ctx["context_tokens"] / ctx["context_limit"] * 100
        if pct >= CONTEXT_FULL_PCT:
            add("context_full", "warning", f"The conversation fills {pct:.0f}% of the context window",
                "Start a new chat or raise the context length so earlier text is not dropped.")
    if len(history) >= 2 and all((s.get("queue") or {}).get("waiting", 0) > 0 for s in history[-2:]):
        waiting = now["queue"]["waiting"]
        add("queue_wait", "info", f"{waiting} request{'s' if waiting != 1 else ''} waiting for the engine",
            "Every engine slot is busy. Waiting requests start in turn, one client at a time, as slots free.")
    cpu = [s.get("cpu_pct") for s in history[-5:]]
    if len(cpu) == 5 and all(v is not None and v >= CPU_BUSY_PCT for v in cpu):
        add("cpu_busy", "info", "The CPU has been fully busy for 10 seconds",
            "Other apps may feel slow. Close background work or reduce engine threads in Power mode.")
    return out


class ResourceMonitor:
    """Samples while read; stops after ``idle_stop`` seconds without readers."""

    def __init__(self, engine, interval=2.0, history=300, idle_stop=30.0):
        self.engine = engine
        self.interval = interval
        self.idle_stop = idle_stop
        self.samples: deque[dict] = deque(maxlen=history)
        self.lock = threading.Lock()
        self.sequence = 0
        self.last_read = 0.0
        self.thread = None
        self.sensors: dict[str, dict] = {}
        self._pdh = self._nvml = None
        self._cpu_prev = None
        self._engine_cpu_prev = None

    # --- lifecycle -------------------------------------------------------------
    def _ensure_running(self):
        with self.lock:
            self.last_read = time.monotonic()
            if self.thread is not None and self.thread.is_alive():
                return
            self.thread = threading.Thread(target=self._run, name="vulcaris-monitor", daemon=True)
            self.thread.start()

    def _run(self):
        self._open_sensors()
        try:
            while time.monotonic() - self.last_read < self.idle_stop:
                begun = time.perf_counter()
                self._record()
                time.sleep(max(0.05, self.interval - (time.perf_counter() - begun)))
        finally:
            self._close_sensors()

    def _open_sensors(self):
        sensors = {}
        if WINDOWS:
            try:
                self._pdh = _Pdh()
                missing = [k for k in _Pdh.PATHS if k not in self._pdh.counters]
                sensors["windows_counters"] = {"available": True,
                                               "detail": "Missing: " + ", ".join(missing) if missing else None}
            except (OSError, AttributeError) as exc:
                self._pdh = None
                sensors["windows_counters"] = {"available": False, "detail": f"Performance counters unavailable ({exc})"}
        else:
            sensors["windows_counters"] = {"available": False, "detail": "Windows only"}
        if any(getattr(g, "backend", "") == "cuda" for g in self.engine.hardware.gpus) or WINDOWS:
            try:
                self._nvml = _Nvml()
                sensors["nvidia"] = {"available": bool(self._nvml.devices),
                                     "detail": None if self._nvml.devices else "No NVIDIA GPU found"}
            except (OSError, AttributeError):
                self._nvml = None
                sensors["nvidia"] = {"available": False, "detail": "NVIDIA driver library not found"}
        self.sensors = sensors

    def _close_sensors(self):
        for sensor in (self._pdh, self._nvml):
            try:
                if sensor is not None:
                    sensor.close()
            except OSError:
                pass
        self._pdh = self._nvml = None
        self._cpu_prev = self._engine_cpu_prev = None

    # --- sampling ---------------------------------------------------------------
    def _engine_slots(self):
        state = self.engine.state
        if state.backend_mode != "llama-server" or state.lifecycle != "ready" or not state.upstream_url:
            return None
        try:
            with urllib.request.urlopen(state.upstream_url + "/slots", timeout=0.75) as response:
                return slot_state(json.load(response))
        except (OSError, ValueError):
            return None

    def sample(self) -> dict:
        begun = time.perf_counter()
        counters = self._pdh.collect() if self._pdh else {}
        cpu = counters.get("cpu", {}).get("_Total")
        gpus = []
        if self._nvml:
            try:
                gpus = self._nvml.sample()
            except OSError:
                gpus = []
        names = [g.name for g in self.engine.hardware.gpus]
        gpus = match_adapters(gpus, pdh_adapters(counters) if counters else {}, names)
        memory = _memory_status() if WINDOWS else None
        state = self.engine.state
        process = state.process if state.process is not None and state.process.poll() is None else None
        engine = {"lifecycle": state.lifecycle, "pid": process.pid if process else None}
        if process is not None:
            if counters:
                engine["gpu_memory"] = process_gpu_memory(counters, process.pid)
            # Experts copied into pinned RAM are mapped for the GPU and count as shared GPU memory.
            plan, command = state.active_plan, state.command or []
            if plan is not None and getattr(plan, "pinned_experts", False) and "--load-mode" in command:
                engine["pinned_gib"] = round(plan.ram_allocated_gb, 2)
            handle = getattr(process, "_handle", None)
            usage = _process_usage(int(handle)) if WINDOWS and handle is not None else None
            if usage:
                now, seconds = time.monotonic(), usage.pop("cpu_seconds")
                prev = self._engine_cpu_prev
                if seconds is not None and prev and prev[2] == process.pid and now > prev[0]:
                    cores = os.cpu_count() or 1
                    usage["cpu_pct"] = round(min(100.0, (seconds - prev[1]) / (now - prev[0]) / cores * 100), 1)
                self._engine_cpu_prev = (now, seconds, process.pid) if seconds is not None else None
                engine.update(usage)
        context = self._engine_slots() if process is not None else None
        activity = self.engine.api_activity
        active = activity.active
        processing = context["processing"] if context else 0
        admission = getattr(self.engine, "admission", None)
        if admission is not None:
            waiting = admission.counts()[1]
        else:
            waiting = max(0, active - max(processing, 1 if active else 0))
        sample = {
            "time": time.time(),
            "cpu_pct": _round(min(100.0, cpu), 1) if cpu is not None else None,
            "memory": memory,
            "gpus": gpus,
            "engine": engine,
            "context": context,
            "queue": {"active": active, "processing": processing, "waiting": waiting,
                      "slots": len(context["slots"]) if context else None},
        }
        sample["sample_ms"] = round((time.perf_counter() - begun) * 1000, 2)
        return sample

    def _record(self):
        try:
            sample = self.sample()
        except Exception as exc:  # a sensor fault must never stop the app
            sample = {"time": time.time(), "error": type(exc).__name__}
        with self.lock:
            self.sequence += 1
            sample["seq"] = self.sequence
            self.samples.append(sample)

    # --- API --------------------------------------------------------------------
    def snapshot(self, since: int = 0) -> dict:
        self._ensure_running()
        with self.lock:
            history = list(self.samples)
            sequence = self.sequence
        newer = [s for s in history if s["seq"] > since]
        costs = sorted(s["sample_ms"] for s in history if "sample_ms" in s)
        return {
            "interval_s": self.interval,
            "sequence": sequence,
            "samples": newer,
            "latest": history[-1] if history else None,
            "sensors": self.sensors,
            "warnings": warnings_for(history, self.engine.hardware.gpus),
            "sampler": {"sample_ms_median": costs[len(costs) // 2] if costs else None},
        }
