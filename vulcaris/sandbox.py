"""Isolated execution boundary for untrusted model-generated Python code.

On Windows, executes grading tests inside a zero-capability Windows AppContainer
token (`PROC_THREAD_ATTRIBUTE_SECURITY_CAPABILITIES` with 0 capabilities) paired
with a restrictive Windows Job Object:
- Kernel-blocked outbound/inbound network access (no internetClient / privateNetwork capabilities).
- Kernel-blocked read/write access to user folders, repositories, `~/.vulcaris`, chats, profiles, and models.
- Read-only ACL (`RX`) on the grading harness directory; read/write (`F`) only on an ephemeral scratch dir.
- Job Object process cap, memory cap (`512 MiB`), die-on-unhandled-exception, and kill-on-close.
- Bounded wall-clock runtime and bounded stdout/stderr capture.
"""

from __future__ import annotations

import json
import os
import secrets
import shutil
import subprocess
import sys
import tempfile
import threading
import time
import unittest
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from vulcaris.storage import vulcaris_home

# Preserve the Windows sandbox identity and existing access rules.
APPCONTAINER_NAME = "BenchLM.CodingSandbox.v1"
APPCONTAINER_DISPLAY = "Vulcaris Coding Evaluation Sandbox"
APPCONTAINER_DESC = "Zero-capability isolated sandbox for Vulcaris coding evaluations"

MAX_CAPTURE_BYTES = 64 * 1024
DEFAULT_MEMORY_LIMIT_BYTES = 512 * 1024 * 1024


@dataclass
class IsolationStatus:
    available: bool
    mechanism: str
    verified: bool
    network_blocked: bool
    user_files_blocked: bool
    detail: str

    def to_dict(self) -> dict[str, Any]:
        return {
            "available": self.available,
            "mechanism": self.mechanism,
            "verified": self.verified,
            "network_blocked": self.network_blocked,
            "user_files_blocked": self.user_files_blocked,
            "detail": self.detail,
        }


@dataclass
class SandboxRunResult:
    returncode: int
    timed_out: bool
    stdout: str
    stderr: str
    elapsed_ms: float
    verdict: dict[str, Any] | None = None


# Pure-stdlib worker script staged into a read-only (`RX`) bootstrap folder for the AppContainer.
# Avoids loading GUI/user32 DLLs and works identically in source Python and PyInstaller builds.
_WORKER_SCRIPT = r'''from __future__ import annotations

import json
import os
import sys
import unittest
from pathlib import Path
from typing import Any

MAX_CAPTURE_BYTES = 64 * 1024


class _BoundedStringIO:
    def __init__(self, limit: int) -> None:
        self.limit = limit
        self._parts: list[str] = []
        self._len = 0

    def write(self, s: str) -> int:
        if not s:
            return 0
        rem = self.limit - self._len
        if rem > 0:
            piece = s[:rem]
            self._parts.append(piece)
            self._len += len(piece)
        return len(s)

    def flush(self) -> None:
        return

    def getvalue(self) -> str:
        return "".join(self._parts)


def sandbox_worker_main(argv: list[str]) -> int:
    for fd, attr in ((1, "stdout"), (2, "stderr")):
        cur = getattr(sys, attr, None)
        need_rebind = cur is None
        if not need_rebind:
            try:
                cur.fileno()
            except Exception:
                need_rebind = True
        if need_rebind:
            try:
                setattr(sys, attr, os.fdopen(fd, "w", encoding="utf-8", errors="replace", closefd=False))
            except OSError:
                pass

    if len(argv) < 3:
        if sys.stderr is not None:
            sys.stderr.write("Usage: --sandbox-worker <grade_dir> <work_dir> <nonce>\n")
        return 2

    grade_dir = Path(argv[0]).resolve()
    work_dir = Path(argv[1]).resolve()
    nonce = argv[2]

    clean_path: list[str] = [str(work_dir), str(grade_dir)]
    for entry in list(sys.path):
        if not entry:
            continue
        p = Path(entry).resolve()
        low = str(p).lower()
        if "site-packages" in low or "dist-packages" in low:
            continue
        if p == Path.cwd().resolve() and p not in (work_dir, grade_dir):
            continue
        clean_path.append(str(p))
    sys.path[:] = clean_path
    os.chdir(work_dir)

    exe_dir = Path(sys.executable).resolve().parent
    allowed_roots = tuple(
        os.path.normcase(str(p))
        for p in (
            work_dir,
            grade_dir,
            exe_dir,
            Path(sys.base_prefix).resolve(),
            Path(sys.prefix).resolve(),
        )
    )

    def _audit_hook(event: str, args: tuple[Any, ...]) -> None:
        if event.startswith(("socket.", "urllib.", "ftplib.", "poplib.", "smtplib.", "telnetlib.")):
            raise PermissionError(f"Network operation blocked by sandbox audit hook: {event}")
        if event in ("subprocess.Popen", "os.system", "os.spawn", "os.posix_spawn", "os.startfile"):
            raise PermissionError(f"Process creation blocked by sandbox audit hook: {event}")
        if event == "open" and args:
            target = args[0]
            mode = str(args[1]) if len(args) > 1 else "r"
            if isinstance(target, (str, bytes, os.PathLike)):
                raw_str = os.fsdecode(target)
                if raw_str in ("nul", "NUL", "/dev/null"):
                    return
                resolved = os.path.normcase(os.path.abspath(raw_str))
                is_write = any(ch in mode for ch in ("w", "a", "x", "+"))
                if is_write:
                    work_norm = os.path.normcase(str(work_dir))
                    if resolved != work_norm and not resolved.startswith(work_norm + os.sep):
                        raise PermissionError(f"Write outside sandbox workspace blocked: {raw_str}")
                else:
                    if not any(resolved == r or resolved.startswith(r + os.sep) for r in allowed_roots):
                        raise PermissionError(f"Read outside sandbox roots blocked: {raw_str}")

    sys.addaudithook(_audit_hook)

    loader = unittest.TestLoader()
    suite = loader.discover(start_dir=str(grade_dir), pattern="test_*.py")

    all_ids: list[str] = []

    def _collect_ids(s: unittest.TestSuite) -> None:
        for item in s:
            if isinstance(item, unittest.TestSuite):
                _collect_ids(item)
            elif item is not None:
                all_ids.append(item.id().split(".")[-1])

    _collect_ids(suite)

    stream_buf = _BoundedStringIO(MAX_CAPTURE_BYTES // 2)
    runner = unittest.TextTestRunner(stream=stream_buf, verbosity=2)
    result = runner.run(suite)

    failed_ids: set[str] = set()
    for test_case, _tb in list(result.failures) + list(result.errors):
        failed_ids.add(test_case.id().split(".")[-1])

    checks = {tid: (tid not in failed_ids) for tid in all_ids}
    passed = result.wasSuccessful() and result.testsRun > 0 and len(all_ids) == result.testsRun

    payload = {
        "nonce": nonce,
        "passed": passed,
        "tests_run": result.testsRun,
        "checks": checks,
        "output": stream_buf.getvalue(),
    }
    verdict_line = f"\n__VULCARIS_VERDICT__:{json.dumps(payload)}\n".encode("utf-8")
    try:
        os.write(1, verdict_line)
    except OSError:
        if sys.stdout is not None:
            sys.stdout.write(verdict_line.decode("utf-8"))
            sys.stdout.flush()
    return 0 if passed else 1


if __name__ == "__main__":
    raise SystemExit(sandbox_worker_main(sys.argv[1:]))
'''


def sandbox_worker_main(argv: list[str]) -> int:
    """In-process entry point forwarding to the standalone worker logic."""
    ns: dict[str, Any] = {}
    exec(_WORKER_SCRIPT, ns)
    return int(ns["sandbox_worker_main"](argv))


# ---------------------------------------------------------------------------
# Windows AppContainer + Job Object Kernel Isolation Implementation
# ---------------------------------------------------------------------------

if os.name == "nt":
    import ctypes
    from ctypes import wintypes

    kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
    advapi32 = ctypes.WinDLL("advapi32", use_last_error=True)
    userenv = ctypes.WinDLL("userenv", use_last_error=True)

    EXTENDED_STARTUPINFO_PRESENT = 0x00080000
    CREATE_NO_WINDOW = 0x08000000
    CREATE_SUSPENDED = 0x00000004
    CREATE_UNICODE_ENVIRONMENT = 0x00000400
    STARTF_USESTDHANDLES = 0x00000100
    HANDLE_FLAG_INHERIT = 0x00000001
    PROC_THREAD_ATTRIBUTE_SECURITY_CAPABILITIES = 0x00020009

    JOB_OBJECT_LIMIT_ACTIVE_PROCESS = 0x00000008
    JOB_OBJECT_LIMIT_PROCESS_MEMORY = 0x00000100
    JOB_OBJECT_LIMIT_JOB_MEMORY = 0x00000200
    JOB_OBJECT_LIMIT_DIE_ON_UNHANDLED_EXCEPTION = 0x00000400
    JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE = 0x00002000
    JobObjectExtendedLimitInformation = 9

    WAIT_TIMEOUT = 0x00000102
    GENERIC_READ = 0x80000000
    OPEN_EXISTING = 3
    FILE_SHARE_READ = 1
    FILE_SHARE_WRITE = 2

    class SECURITY_ATTRIBUTES(ctypes.Structure):
        _fields_ = [
            ("nLength", wintypes.DWORD),
            ("lpSecurityDescriptor", ctypes.c_void_p),
            ("bInheritHandle", wintypes.BOOL),
        ]

    class SECURITY_CAPABILITIES(ctypes.Structure):
        _fields_ = [
            ("AppContainerSid", ctypes.c_void_p),
            ("Capabilities", ctypes.c_void_p),
            ("CapabilityCount", wintypes.DWORD),
            ("Reserved", wintypes.DWORD),
        ]

    class STARTUPINFOW(ctypes.Structure):
        _fields_ = [
            ("cb", wintypes.DWORD),
            ("lpReserved", wintypes.LPWSTR),
            ("lpDesktop", wintypes.LPWSTR),
            ("lpTitle", wintypes.LPWSTR),
            ("dwX", wintypes.DWORD),
            ("dwY", wintypes.DWORD),
            ("dwXSize", wintypes.DWORD),
            ("dwYSize", wintypes.DWORD),
            ("dwXCountChars", wintypes.DWORD),
            ("dwYCountChars", wintypes.DWORD),
            ("dwFillAttribute", wintypes.DWORD),
            ("dwFlags", wintypes.DWORD),
            ("wShowWindow", wintypes.WORD),
            ("cbReserved2", wintypes.WORD),
            ("lpReserved2", ctypes.c_void_p),
            ("hStdInput", wintypes.HANDLE),
            ("hStdOutput", wintypes.HANDLE),
            ("hStdError", wintypes.HANDLE),
        ]

    class STARTUPINFOEXW(ctypes.Structure):
        _fields_ = [
            ("StartupInfo", STARTUPINFOW),
            ("lpAttributeList", ctypes.c_void_p),
        ]

    class PROCESS_INFORMATION(ctypes.Structure):
        _fields_ = [
            ("hProcess", wintypes.HANDLE),
            ("hThread", wintypes.HANDLE),
            ("dwProcessId", wintypes.DWORD),
            ("dwThreadId", wintypes.DWORD),
        ]

    class IO_COUNTERS(ctypes.Structure):
        _fields_ = [
            ("ReadOperationCount", ctypes.c_uint64),
            ("WriteOperationCount", ctypes.c_uint64),
            ("OtherOperationCount", ctypes.c_uint64),
            ("ReadTransferCount", ctypes.c_uint64),
            ("WriteTransferCount", ctypes.c_uint64),
            ("OtherTransferCount", ctypes.c_uint64),
        ]

    class JOBOBJECT_BASIC_LIMIT_INFORMATION(ctypes.Structure):
        _fields_ = [
            ("PerProcessUserTimeLimit", ctypes.c_int64),
            ("PerJobUserTimeLimit", ctypes.c_int64),
            ("LimitFlags", wintypes.DWORD),
            ("MinimumWorkingSetSize", ctypes.c_size_t),
            ("MaximumWorkingSetSize", ctypes.c_size_t),
            ("ActiveProcessLimit", wintypes.DWORD),
            ("Affinity", ctypes.c_size_t),
            ("PriorityClass", wintypes.DWORD),
            ("SchedulingClass", wintypes.DWORD),
        ]

    class JOBOBJECT_EXTENDED_LIMIT_INFORMATION(ctypes.Structure):
        _fields_ = [
            ("BasicLimitInformation", JOBOBJECT_BASIC_LIMIT_INFORMATION),
            ("IoInfo", IO_COUNTERS),
            ("ProcessMemoryLimit", ctypes.c_size_t),
            ("JobMemoryLimit", ctypes.c_size_t),
            ("PeakProcessMemoryUsed", ctypes.c_size_t),
            ("PeakJobMemoryUsed", ctypes.c_size_t),
        ]

    userenv.CreateAppContainerProfile.argtypes = [
        wintypes.LPCWSTR,
        wintypes.LPCWSTR,
        wintypes.LPCWSTR,
        ctypes.c_void_p,
        wintypes.DWORD,
        ctypes.POINTER(ctypes.c_void_p),
    ]
    userenv.CreateAppContainerProfile.restype = ctypes.c_long

    userenv.DeriveAppContainerSidFromAppContainerName.argtypes = [
        wintypes.LPCWSTR,
        ctypes.POINTER(ctypes.c_void_p),
    ]
    userenv.DeriveAppContainerSidFromAppContainerName.restype = ctypes.c_long

    advapi32.ConvertSidToStringSidW.argtypes = [
        ctypes.c_void_p,
        ctypes.POINTER(wintypes.LPWSTR),
    ]
    advapi32.ConvertSidToStringSidW.restype = wintypes.BOOL
    advapi32.FreeSid.argtypes = [ctypes.c_void_p]
    advapi32.FreeSid.restype = ctypes.c_void_p

    kernel32.InitializeProcThreadAttributeList.argtypes = [
        ctypes.c_void_p,
        wintypes.DWORD,
        wintypes.DWORD,
        ctypes.POINTER(ctypes.c_size_t),
    ]
    kernel32.InitializeProcThreadAttributeList.restype = wintypes.BOOL

    kernel32.UpdateProcThreadAttribute.argtypes = [
        ctypes.c_void_p,
        wintypes.DWORD,
        ctypes.c_size_t,
        ctypes.c_void_p,
        ctypes.c_size_t,
        ctypes.c_void_p,
        ctypes.c_void_p,
    ]
    kernel32.UpdateProcThreadAttribute.restype = wintypes.BOOL

    kernel32.DeleteProcThreadAttributeList.argtypes = [ctypes.c_void_p]
    kernel32.DeleteProcThreadAttributeList.restype = None

    kernel32.CreateProcessW.argtypes = [
        wintypes.LPCWSTR,
        wintypes.LPWSTR,
        ctypes.c_void_p,
        ctypes.c_void_p,
        wintypes.BOOL,
        wintypes.DWORD,
        ctypes.c_void_p,
        wintypes.LPCWSTR,
        ctypes.c_void_p,
        ctypes.POINTER(PROCESS_INFORMATION),
    ]
    kernel32.CreateProcessW.restype = wintypes.BOOL

    kernel32.CreateJobObjectW.argtypes = [ctypes.c_void_p, wintypes.LPCWSTR]
    kernel32.CreateJobObjectW.restype = wintypes.HANDLE

    kernel32.SetInformationJobObject.argtypes = [
        wintypes.HANDLE,
        ctypes.c_int,
        ctypes.c_void_p,
        ctypes.c_DWORD if hasattr(ctypes, "c_DWORD") else wintypes.DWORD,
    ]
    kernel32.SetInformationJobObject.restype = wintypes.BOOL

    kernel32.AssignProcessToJobObject.argtypes = [wintypes.HANDLE, wintypes.HANDLE]
    kernel32.AssignProcessToJobObject.restype = wintypes.BOOL

    kernel32.TerminateJobObject.argtypes = [wintypes.HANDLE, wintypes.UINT]
    kernel32.TerminateJobObject.restype = wintypes.BOOL


_RUNTIME_LOCK = threading.Lock()
_CACHED_ISOLATION: IsolationStatus | None = None
_RUNTIME_PREPARED_FOR_SID: str | None = None
_PREPARED_CMD: list[str] | None = None

_SAFE_FROZEN_EXTS = (
    "_socket.pyd",
    "select.pyd",
    "unicodedata.pyd",
    "_hashlib.pyd",
    "_decimal.pyd",
    "_bz2.pyd",
    "_lzma.pyd",
    "pyexpat.pyd",
)


def _get_or_create_appcontainer_sid() -> tuple[ctypes.c_void_p, str]:
    psid = ctypes.c_void_p()
    hr = userenv.CreateAppContainerProfile(
        APPCONTAINER_NAME,
        APPCONTAINER_DISPLAY,
        APPCONTAINER_DESC,
        None,
        0,
        ctypes.byref(psid),
    )
    if hr != 0:
        hr2 = userenv.DeriveAppContainerSidFromAppContainerName(
            APPCONTAINER_NAME,
            ctypes.byref(psid),
        )
        if hr2 != 0 or not psid.value:
            raise OSError(f"Unable to initialize Windows AppContainer SID (hr=0x{hr & 0xFFFFFFFF:08x})")

    raw_str = wintypes.LPWSTR()
    if not advapi32.ConvertSidToStringSidW(psid, ctypes.byref(raw_str)):
        advapi32.FreeSid(psid)
        raise OSError("ConvertSidToStringSidW failed")
    try:
        sid_str = str(raw_str.value)
    finally:
        kernel32.LocalFree(raw_str)
    return psid, sid_str


def _grant_sid_acl(path: Path, sid_str: str, perm: str = "RX", recursive: bool = True) -> None:
    spec = f"*{sid_str}:(OI)(CI)({perm})" if path.is_dir() and recursive else f"*{sid_str}:({perm})"
    res = subprocess.run(
        ["icacls", str(path), "/grant", spec, "/Q"],
        capture_output=True,
        text=True,
        timeout=15,
        check=False,
        creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
    )
    if res.returncode != 0:
        raise OSError(f"icacls failed for {path}: {(res.stderr or res.stdout).strip()}")


def _copy_if_changed(src: Path, dst: Path) -> None:
    if dst.is_file():
        s_st, d_st = src.stat(), dst.stat()
        if s_st.st_size == d_st.st_size and abs(s_st.st_mtime - d_st.st_mtime) < 1.0:
            return
    tmp = dst.with_name(f"{dst.name}.{os.getpid()}.tmp")
    shutil.copy2(src, tmp)
    tmp.replace(dst)


def _prepare_worker_command(sid_str: str) -> list[str]:
    """Prepare the pure-console Python worker runtime with RX access for our AppContainer SID."""
    global _RUNTIME_PREPARED_FOR_SID, _PREPARED_CMD
    with _RUNTIME_LOCK:
        if _RUNTIME_PREPARED_FOR_SID == sid_str and _PREPARED_CMD is not None:
            return list(_PREPARED_CMD)

        if getattr(sys, "frozen", False):
            meipass = Path(getattr(sys, "_MEIPASS"))
            bundled_py_dir = meipass / "vulcaris" / "sandbox_py"
            bundled_exe = bundled_py_dir / "python.exe"
            bundled_zip = next(bundled_py_dir.glob("python*.zip"), None) if bundled_py_dir.is_dir() else None
            if not (bundled_exe.is_file() and bundled_zip and bundled_zip.is_file()):
                raise FileNotFoundError("Packaged sandbox Python runtime not found in bundle.")

            rt_dir = Path(tempfile.gettempdir()) / "vulcaris_sbx_py_rt"
            rt_dir.mkdir(parents=True, exist_ok=True)

            _copy_if_changed(bundled_exe, rt_dir / "python.exe")
            _copy_if_changed(bundled_zip, rt_dir / bundled_zip.name)

            # Copy matching pythonXY.dll, VCRUNTIME, and safe stdlib .pyd extensions from _MEIPASS
            for pattern in ("python*.dll", "vcruntime*.dll", "ucrtbase.dll", "libcrypto*.dll"):
                for dll in meipass.glob(pattern):
                    if dll.is_file():
                        _copy_if_changed(dll, rt_dir / dll.name)
            for ext_name in _SAFE_FROZEN_EXTS:
                cand = meipass / ext_name
                if not cand.is_file():
                    cand = meipass / "_internal" / ext_name
                if cand.is_file():
                    _copy_if_changed(cand, rt_dir / ext_name)

            pth_file = rt_dir / (bundled_zip.stem + "._pth")
            pth_content = f"{bundled_zip.name}\n.\n"
            if not pth_file.is_file() or pth_file.read_text(encoding="utf-8") != pth_content:
                pth_file.write_text(pth_content, encoding="utf-8")

            worker_py = rt_dir / "worker_entry.py"
            if not worker_py.is_file() or worker_py.read_text(encoding="utf-8") != _WORKER_SCRIPT:
                worker_py.write_text(_WORKER_SCRIPT, encoding="utf-8")

            _grant_sid_acl(rt_dir, sid_str, perm="RX", recursive=True)
            _PREPARED_CMD = [str(rt_dir / "python.exe"), "-I", "-B", str(worker_py)]
            _RUNTIME_PREPARED_FOR_SID = sid_str
            return list(_PREPARED_CMD)

        # The Windows venv redirector needs a child process. Start the base
        # interpreter directly so the one-process Job limit stays in effect.
        root = Path(sys.base_prefix).resolve()
        interpreter = Path(sys.executable).resolve()
        if sys.prefix != sys.base_prefix:
            base = Path(getattr(sys, "_base_executable", None) or root / "python.exe").resolve()
            if base.parent != root or not base.is_file():
                raise RuntimeError("Cannot locate the base Python interpreter for AppContainer.")
            interpreter = base
        prog_files = Path(os.environ.get("ProgramFiles", r"C:\Program Files")).resolve()
        if not root.is_relative_to(prog_files):
            _grant_sid_acl(root, sid_str, perm="RX", recursive=True)

        boot_dir = Path(tempfile.gettempdir()) / "vulcaris_sbx_boot"
        boot_dir.mkdir(parents=True, exist_ok=True)
        boot_script = boot_dir / "worker_entry.py"
        if not boot_script.is_file() or boot_script.read_text(encoding="utf-8") != _WORKER_SCRIPT:
            boot_script.write_text(_WORKER_SCRIPT, encoding="utf-8")
        _grant_sid_acl(boot_dir, sid_str, perm="RX", recursive=True)

        _PREPARED_CMD = [str(interpreter), "-I", "-B", str(boot_script)]
        _RUNTIME_PREPARED_FOR_SID = sid_str
        return list(_PREPARED_CMD)


def _build_environment_block(env: dict[str, str]) -> ctypes.Array[ctypes.c_wchar]:
    norm = {k.upper(): v for k, v in env.items() if "=" not in k and "\x00" not in k and "\x00" not in v}
    pieces = [f"{k}={v}" for k, v in sorted(norm.items())]
    raw = "\x00".join(pieces) + "\x00\x00"
    return ctypes.create_unicode_buffer(raw)


def _run_windows_appcontainer(
    cmd: list[str],
    cwd: Path,
    temp_dir: Path,
    psid: ctypes.c_void_p,
    timeout_s: float = 10.0,
    memory_limit_bytes: int = DEFAULT_MEMORY_LIMIT_BYTES,
) -> SandboxRunResult:
    """Spawn `cmd` inside the Windows AppContainer + Job Object and capture bounded output."""
    import contextlib
    import msvcrt

    sa = SECURITY_ATTRIBUTES(ctypes.sizeof(SECURITY_ATTRIBUTES), None, True)

    out_r, out_w = wintypes.HANDLE(), wintypes.HANDLE()
    err_r, err_w = wintypes.HANDLE(), wintypes.HANDLE()
    if not kernel32.CreatePipe(ctypes.byref(out_r), ctypes.byref(out_w), ctypes.byref(sa), 0):
        raise OSError("CreatePipe(stdout) failed")
    if not kernel32.CreatePipe(ctypes.byref(err_r), ctypes.byref(err_w), ctypes.byref(sa), 0):
        kernel32.CloseHandle(out_r)
        kernel32.CloseHandle(out_w)
        raise OSError("CreatePipe(stderr) failed")

    kernel32.SetHandleInformation(out_r, HANDLE_FLAG_INHERIT, 0)
    kernel32.SetHandleInformation(err_r, HANDLE_FLAG_INHERIT, 0)

    nul_h = kernel32.CreateFileW(
        "NUL",
        GENERIC_READ,
        FILE_SHARE_READ | FILE_SHARE_WRITE,
        ctypes.byref(sa),
        OPEN_EXISTING,
        0,
        None,
    )

    attr_size = ctypes.c_size_t(0)
    kernel32.InitializeProcThreadAttributeList(None, 1, 0, ctypes.byref(attr_size))
    attr_buf = ctypes.create_string_buffer(attr_size.value)
    if not kernel32.InitializeProcThreadAttributeList(attr_buf, 1, 0, ctypes.byref(attr_size)):
        raise OSError("InitializeProcThreadAttributeList failed")

    sec_caps = SECURITY_CAPABILITIES(
        AppContainerSid=psid.value,
        Capabilities=None,
        CapabilityCount=0,
        Reserved=0,
    )

    h_job = kernel32.CreateJobObjectW(None, None)
    if not h_job:
        kernel32.DeleteProcThreadAttributeList(attr_buf)
        raise OSError("CreateJobObjectW failed")

    pi = PROCESS_INFORMATION()
    t0 = time.perf_counter()
    try:
        if not kernel32.UpdateProcThreadAttribute(
            attr_buf,
            0,
            PROC_THREAD_ATTRIBUTE_SECURITY_CAPABILITIES,
            ctypes.byref(sec_caps),
            ctypes.sizeof(sec_caps),
            None,
            None,
        ):
            raise OSError("UpdateProcThreadAttribute(SECURITY_CAPABILITIES) failed")

        ext_info = JOBOBJECT_EXTENDED_LIMIT_INFORMATION()
        ext_info.BasicLimitInformation.LimitFlags = (
            JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE
            | JOB_OBJECT_LIMIT_ACTIVE_PROCESS
            | JOB_OBJECT_LIMIT_PROCESS_MEMORY
            | JOB_OBJECT_LIMIT_JOB_MEMORY
            | JOB_OBJECT_LIMIT_DIE_ON_UNHANDLED_EXCEPTION
        )
        ext_info.BasicLimitInformation.ActiveProcessLimit = 1
        ext_info.ProcessMemoryLimit = memory_limit_bytes
        ext_info.JobMemoryLimit = memory_limit_bytes
        if not kernel32.SetInformationJobObject(
            h_job,
            JobObjectExtendedLimitInformation,
            ctypes.byref(ext_info),
            ctypes.sizeof(ext_info),
        ):
            raise OSError("SetInformationJobObject(ExtendedLimit) failed")

        si = STARTUPINFOEXW()
        si.StartupInfo.cb = ctypes.sizeof(STARTUPINFOEXW)
        si.StartupInfo.dwFlags = STARTF_USESTDHANDLES
        si.StartupInfo.hStdInput = nul_h
        si.StartupInfo.hStdOutput = out_w
        si.StartupInfo.hStdError = err_w
        si.lpAttributeList = ctypes.cast(attr_buf, ctypes.c_void_p)

        sys_root = os.environ.get("SystemRoot", r"C:\Windows")
        sys_drive = os.environ.get("SystemDrive", "C:")
        clean_env = {
            "SYSTEMDRIVE": sys_drive,
            "SYSTEMROOT": sys_root,
            "WINDIR": sys_root,
            "COMSPEC": rf"{sys_root}\System32\cmd.exe",
            "PATH": rf"{sys_root}\System32;{sys_root}",
            "TEMP": str(temp_dir),
            "TMP": str(temp_dir),
            "LOCALAPPDATA": str(temp_dir),
            "APPDATA": str(temp_dir),
            "USERPROFILE": str(temp_dir),
            "HOME": str(temp_dir),
            "PYTHONDONTWRITEBYTECODE": "1",
            "PYTHONUTF8": "1",
            "PYTHONNOUSERSITE": "1",
        }
        env_block = _build_environment_block(clean_env)
        cmd_line = ctypes.create_unicode_buffer(subprocess.list2cmdline(cmd))

        flags = (
            EXTENDED_STARTUPINFO_PRESENT
            | CREATE_NO_WINDOW
            | CREATE_SUSPENDED
            | CREATE_UNICODE_ENVIRONMENT
        )
        ok = kernel32.CreateProcessW(
            None,
            cmd_line,
            None,
            None,
            True,
            flags,
            ctypes.byref(env_block),
            str(cwd),
            ctypes.byref(si),
            ctypes.byref(pi),
        )
        kernel32.CloseHandle(out_w)
        out_w = wintypes.HANDLE()
        kernel32.CloseHandle(err_w)
        err_w = wintypes.HANDLE()
        if nul_h and nul_h != wintypes.HANDLE(-1).value:
            kernel32.CloseHandle(nul_h)
            nul_h = wintypes.HANDLE()

        if not ok:
            err_code = ctypes.get_last_error()
            raise OSError(f"CreateProcessW in AppContainer failed (WinError {err_code})")

        if not kernel32.AssignProcessToJobObject(h_job, pi.hProcess):
            kernel32.TerminateProcess(pi.hProcess, 1)
            raise OSError("AssignProcessToJobObject failed")

        kernel32.ResumeThread(pi.hThread)

        stdout_chunks: list[bytes] = []
        stderr_chunks: list[bytes] = []

        def _drain(h_pipe: wintypes.HANDLE, sink: list[bytes]) -> None:
            fd = msvcrt.open_osfhandle(h_pipe.value, os.O_RDONLY)
            total = 0
            try:
                while True:
                    chunk = os.read(fd, 4096)
                    if not chunk:
                        break
                    if total < MAX_CAPTURE_BYTES:
                        keep = chunk[: MAX_CAPTURE_BYTES - total]
                        sink.append(keep)
                        total += len(keep)
            except OSError:
                pass
            finally:
                with contextlib.suppress(OSError):
                    os.close(fd)

        t_out = threading.Thread(target=_drain, args=(out_r, stdout_chunks), daemon=True)
        t_err = threading.Thread(target=_drain, args=(err_r, stderr_chunks), daemon=True)
        out_r = wintypes.HANDLE()
        err_r = wintypes.HANDLE()
        t_out.start()
        t_err.start()

        wait_ms = max(100, int(timeout_s * 1000))
        wait_res = kernel32.WaitForSingleObject(pi.hProcess, wait_ms)
        timed_out = wait_res == WAIT_TIMEOUT
        if timed_out:
            kernel32.TerminateJobObject(h_job, 124)
            kernel32.WaitForSingleObject(pi.hProcess, 2000)

        t_out.join(timeout=2.0)
        t_err.join(timeout=2.0)

        exit_code = wintypes.DWORD(1)
        kernel32.GetExitCodeProcess(pi.hProcess, ctypes.byref(exit_code))
        elapsed_ms = round((time.perf_counter() - t0) * 1000.0, 1)

        return SandboxRunResult(
            returncode=124 if timed_out else int(exit_code.value),
            timed_out=timed_out,
            stdout=b"".join(stdout_chunks).decode("utf-8", errors="replace"),
            stderr=b"".join(stderr_chunks).decode("utf-8", errors="replace"),
            elapsed_ms=elapsed_ms,
        )
    finally:
        for h in (out_r, out_w, err_r, err_w, nul_h, pi.hThread, pi.hProcess, h_job):
            if getattr(h, "value", None) and h.value != wintypes.HANDLE(-1).value:
                kernel32.CloseHandle(h)
        kernel32.DeleteProcThreadAttributeList(attr_buf)


def _run_posix_sandbox(
    cmd: list[str],
    sbx_root: Path,
    work_dir: Path,
    grade_dir: Path,
    tmp_dir: Path,
    timeout_s: float = 10.0,
) -> SandboxRunResult:
    """Execute worker inside Linux bubblewrap (`bwrap --unshare-all`) or macOS `sandbox-exec` when available."""
    t0 = time.perf_counter()
    clean_env = {
        "PATH": "/usr/bin:/bin",
        "HOME": str(tmp_dir),
        "TMPDIR": str(tmp_dir),
        "PYTHONDONTWRITEBYTECODE": "1",
        "PYTHONNOUSERSITE": "1",
    }
    wrapped_cmd: list[str] | None = None
    if sys.platform.startswith("linux") and shutil.which("bwrap"):
        bwrap = shutil.which("bwrap")
        assert bwrap is not None
        wrapped_cmd = [
            bwrap,
            "--unshare-all",
            "--die-with-parent",
            "--ro-bind",
            "/usr",
            "/usr",
            "--ro-bind-try",
            "/lib",
            "/lib",
            "--ro-bind-try",
            "/lib64",
            "/lib64",
            "--ro-bind-try",
            "/bin",
            "/bin",
            "--ro-bind",
            str(Path(sys.base_prefix).resolve()),
            str(Path(sys.base_prefix).resolve()),
            "--ro-bind",
            str(grade_dir),
            str(grade_dir),
            "--bind",
            str(work_dir),
            str(work_dir),
            "--bind",
            str(tmp_dir),
            str(tmp_dir),
            "--dev",
            "/dev",
            "--proc",
            "/proc",
            "--chdir",
            str(work_dir),
            *cmd,
        ]
    elif sys.platform == "darwin" and shutil.which("sandbox-exec"):
        sb_exec = shutil.which("sandbox-exec")
        assert sb_exec is not None
        home_dir = str(Path.home().resolve())
        profile = (
            "(version 1)\n"
            "(deny default)\n"
            "(allow process*)\n"
            "(allow sysctl-read)\n"
            f'(deny file-read* (subpath "{home_dir}"))\n'
            '(allow file-read* (subpath "/usr") (subpath "/System") (subpath "/Library") (subpath "/bin") (subpath "/sbin") (subpath "/private/var/select") (literal "/dev/null") (literal "/dev/urandom"))\n'
            f'(allow file-read* (subpath "{Path(sys.base_prefix).resolve()}"))\n'
            f'(allow file-read* (subpath "{grade_dir}"))\n'
            f'(allow file-read* file-write* (subpath "{work_dir}") (subpath "{tmp_dir}"))\n'
            "(deny network*)\n"
        )
        wrapped_cmd = [sb_exec, "-p", profile, *cmd]

    if not wrapped_cmd:
        raise RuntimeError("No supported OS sandbox binary (bwrap / sandbox-exec) found on this POSIX host.")

    try:
        proc = subprocess.run(
            wrapped_cmd,
            cwd=str(work_dir),
            env=clean_env,
            capture_output=True,
            timeout=timeout_s,
            check=False,
        )
        return SandboxRunResult(
            returncode=proc.returncode,
            timed_out=False,
            stdout=(proc.stdout or b"")[:MAX_CAPTURE_BYTES].decode("utf-8", errors="replace"),
            stderr=(proc.stderr or b"")[:MAX_CAPTURE_BYTES].decode("utf-8", errors="replace"),
            elapsed_ms=round((time.perf_counter() - t0) * 1000.0, 1),
        )
    except subprocess.TimeoutExpired as exc:
        return SandboxRunResult(
            returncode=124,
            timed_out=True,
            stdout=(exc.stdout or b"")[:MAX_CAPTURE_BYTES].decode("utf-8", errors="replace"),
            stderr=(exc.stderr or b"")[:MAX_CAPTURE_BYTES].decode("utf-8", errors="replace"),
            elapsed_ms=round((time.perf_counter() - t0) * 1000.0, 1),
        )


def verify_isolation_boundary(force_recheck: bool = False) -> IsolationStatus:
    """Verify once per process that our isolated execution boundary actually blocks user files & network."""
    global _CACHED_ISOLATION
    if _CACHED_ISOLATION is not None and not force_recheck:
        return _CACHED_ISOLATION

    mech_name = (
        "windows-appcontainer-job"
        if os.name == "nt"
        else ("linux-bubblewrap" if sys.platform.startswith("linux") else "macos-sandbox-exec" if sys.platform == "darwin" else "unsupported-os")
    )
    if mech_name == "unsupported-os":
        _CACHED_ISOLATION = IsolationStatus(
            available=False,
            mechanism=mech_name,
            verified=False,
            network_blocked=False,
            user_files_blocked=False,
            detail="No verified OS sandbox backend for this platform; live untrusted execution disabled.",
        )
        return _CACHED_ISOLATION

    if os.name != "nt" and getattr(sys, "frozen", False):
        _CACHED_ISOLATION = IsolationStatus(
            available=False, mechanism=mech_name, verified=False, network_blocked=False,
            user_files_blocked=False, detail="Isolated Python execution is unavailable in this desktop package.",
        )
        return _CACHED_ISOLATION

    try:
        probe_secret_dir = vulcaris_home()
        probe_repo_dir = Path(__file__).resolve().parent
        probe_test = f'''import socket
import unittest
from pathlib import Path

class TestIsolationProbe(unittest.TestCase):
    def test_blocks_user_vulcaris_home(self) -> None:
        with self.assertRaises(OSError):
            list(Path({str(probe_secret_dir)!r}).iterdir())

    def test_blocks_project_repo(self) -> None:
        with self.assertRaises(OSError):
            Path({str(probe_repo_dir / "server.py")!r}).read_text(encoding="utf-8")

    def test_blocks_loopback_and_outbound_network(self) -> None:
        with self.assertRaises(OSError):
            s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            try:
                s.settimeout(0.5)
                s.connect(("127.0.0.1", 4141))
            finally:
                s.close()
'''
        res = run_isolated_grading(
            workspace_files={"probe.py": "OK = True\n"},
            grading_test_code=probe_test,
            timeout_s=10.0,
            _skip_preflight=True,
        )
        verdict = res.verdict or {}
        checks = verdict.get("checks") or {}
        files_blocked = bool(checks.get("test_blocks_user_vulcaris_home") and checks.get("test_blocks_project_repo"))
        net_blocked = bool(checks.get("test_blocks_loopback_and_outbound_network"))
        ok = bool(verdict.get("passed") and files_blocked and net_blocked)
        _CACHED_ISOLATION = IsolationStatus(
            available=ok,
            mechanism=mech_name,
            verified=ok,
            network_blocked=net_blocked,
            user_files_blocked=files_blocked,
            detail=(
                f"Verified {mech_name} isolation (no network, user folders denied)."
                if ok
                else f"Isolation self-check failed: {res.stderr or res.stdout}"
            ),
        )
    except Exception as exc:
        _CACHED_ISOLATION = IsolationStatus(
            available=False,
            mechanism=mech_name,
            verified=False,
            network_blocked=False,
            user_files_blocked=False,
            detail=f"OS sandbox ({mech_name}) unavailable: {exc}",
        )
    return _CACHED_ISOLATION


def run_isolated_grading(
    workspace_files: dict[str, str],
    grading_test_code: str,
    timeout_s: float = 10.0,
    _skip_preflight: bool = False,
) -> SandboxRunResult:
    """Materialize `workspace_files` and `grading_test_code` in separate dirs and run inside OS sandbox."""
    if not _skip_preflight:
        iso = verify_isolation_boundary()
        if not iso.available:
            raise RuntimeError(iso.detail)

    if os.name != "nt":
        sbx_root = Path(tempfile.mkdtemp(prefix="vulcaris_sbx_"))
        try:
            work_dir = sbx_root / "work"
            grade_dir = sbx_root / "grade"
            tmp_dir = sbx_root / "tmp"
            for d in (work_dir, grade_dir, tmp_dir):
                d.mkdir()
            for rel_path, content in workspace_files.items():
                dest = (work_dir / rel_path).resolve()
                if dest != work_dir and not str(dest).startswith(str(work_dir.resolve()) + os.sep):
                    raise ValueError(f"Rejected path outside sandbox workspace: {rel_path}")
                dest.parent.mkdir(parents=True, exist_ok=True)
                dest.write_text(content, encoding="utf-8")
            (grade_dir / "test_grading.py").write_text(grading_test_code, encoding="utf-8")
            worker_py = grade_dir / "_worker_entry.py"
            worker_py.write_text(_WORKER_SCRIPT, encoding="utf-8")
            nonce = secrets.token_hex(16)
            cmd = [str(Path(sys.executable).resolve()), "-I", "-B", str(worker_py), str(grade_dir), str(work_dir), nonce]
            res = _run_posix_sandbox(cmd, sbx_root, work_dir, grade_dir, tmp_dir, timeout_s=timeout_s)
            marker = "__VULCARIS_VERDICT__:"
            for line in reversed(res.stdout.splitlines()):
                if line.startswith(marker):
                    try:
                        parsed = json.loads(line[len(marker) :])
                        if isinstance(parsed, dict) and parsed.get("nonce") == nonce:
                            res.verdict = parsed
                            break
                    except ValueError:
                        pass
            return res
        finally:
            shutil.rmtree(sbx_root, ignore_errors=True)

    psid, sid_str = _get_or_create_appcontainer_sid()
    try:
        base_cmd = _prepare_worker_command(sid_str)
        sbx_root = Path(tempfile.mkdtemp(prefix="vulcaris_sbx_"))
        try:
            work_dir = sbx_root / "work"
            grade_dir = sbx_root / "grade"
            tmp_dir = sbx_root / "tmp"
            work_dir.mkdir()
            grade_dir.mkdir()
            tmp_dir.mkdir()

            for rel_path, content in workspace_files.items():
                dest = (work_dir / rel_path).resolve()
                if dest != work_dir and not str(dest).startswith(str(work_dir.resolve()) + os.sep):
                    raise ValueError(f"Rejected path outside sandbox workspace: {rel_path}")
                dest.parent.mkdir(parents=True, exist_ok=True)
                dest.write_text(content, encoding="utf-8")

            (grade_dir / "test_grading.py").write_text(grading_test_code, encoding="utf-8")

            _grant_sid_acl(sbx_root, sid_str, perm="RX", recursive=False)
            _grant_sid_acl(grade_dir, sid_str, perm="RX", recursive=True)
            _grant_sid_acl(work_dir, sid_str, perm="F", recursive=True)
            _grant_sid_acl(tmp_dir, sid_str, perm="F", recursive=True)

            nonce = secrets.token_hex(16)
            cmd = [*base_cmd, str(grade_dir), str(work_dir), nonce]
            res = _run_windows_appcontainer(
                cmd=cmd,
                cwd=work_dir,
                temp_dir=tmp_dir,
                psid=psid,
                timeout_s=timeout_s,
            )

            marker = "__VULCARIS_VERDICT__:"
            for line in reversed(res.stdout.splitlines()):
                if line.startswith(marker):
                    try:
                        parsed = json.loads(line[len(marker) :])
                        if isinstance(parsed, dict) and parsed.get("nonce") == nonce:
                            res.verdict = parsed
                            break
                    except ValueError:
                        pass
            return res
        finally:
            shutil.rmtree(sbx_root, ignore_errors=True)
    finally:
        if psid.value:
            advapi32.FreeSid(psid)


def run_isolated_script(
    code: str,
    data_files: dict[str, str] | None = None,
    timeout_s: float = 6.0,
) -> dict[str, Any]:
    """Execute a Python snippet inside the zero-capability OS sandbox with optional read-only context files."""
    if not isinstance(code, str) or not code.strip() or len(code) > 65536:
        raise ValueError("Provide a non-empty Python script of at most 64 KiB.")

    iso = verify_isolation_boundary()
    if not iso.available:
        return {
            "available": False,
            "ok": False,
            "timed_out": False,
            "stdout": "",
            "stderr": iso.detail,
            "elapsed_ms": 0.0,
            "mechanism": iso.mechanism,
        }

    workspace: dict[str, str] = {"_user_script.py": code}
    for raw_name, content in (data_files or {}).items():
        clean_name = os.path.basename(str(raw_name or "")).strip()
        if (
            not clean_name
            or clean_name in ("_user_script.py", "test_grading.py")
            or len(clean_name) > 120
            or any(ch in clean_name for ch in ("/", "\\", "\r", "\n", "\x00"))
        ):
            continue
        if isinstance(content, str) and len(content) <= 250_000:
            workspace[clean_name] = content

    harness = '''import io
import json
import runpy
import sys
import traceback
import unittest

class TestRunUserScript(unittest.TestCase):
    def test_execute(self) -> None:
        out_buf = io.StringIO()
        err_buf = io.StringIO()
        old_out, old_err = sys.stdout, sys.stderr
        ok = True
        try:
            sys.stdout, sys.stderr = out_buf, err_buf
            runpy.run_path("_user_script.py", run_name="__main__")
        except SystemExit as exc:
            if exc.code not in (None, 0):
                ok = False
                err_buf.write(f"Exited with code {exc.code}\\n")
        except BaseException:
            ok = False
            traceback.print_exc(file=err_buf)
        finally:
            sys.stdout, sys.stderr = old_out, old_err
        payload = {"ok": ok, "stdout": out_buf.getvalue()[:16384], "stderr": err_buf.getvalue()[:16384]}
        print("__VULCARIS_SCRIPT_OUT__:" + json.dumps(payload))
        self.assertTrue(ok)
'''
    res = run_isolated_grading(workspace_files=workspace, grading_test_code=harness, timeout_s=timeout_s)
    script_out = ""
    script_err = ""
    script_ok = False
    marker = "__VULCARIS_SCRIPT_OUT__:"
    combined_lines = (res.stdout + "\n" + ((res.verdict or {}).get("output") or "")).splitlines()
    for ln in combined_lines:
        if ln.startswith(marker):
            try:
                parsed = json.loads(ln[len(marker) :])
                script_ok = bool(parsed.get("ok"))
                script_out = str(parsed.get("stdout") or "")
                script_err = str(parsed.get("stderr") or "")
                break
            except ValueError:
                pass
    if res.timed_out:
        script_ok = False
        script_err = (script_err + f"\nTimed out after {timeout_s:.1f}s inside isolated sandbox.").strip()
    elif not script_out and not script_err and not script_ok:
        script_err = (res.stderr or ((res.verdict or {}).get("output") or "")).strip()[:4000]

    return {
        "available": True,
        "ok": script_ok,
        "timed_out": res.timed_out,
        "stdout": script_out,
        "stderr": script_err,
        "elapsed_ms": res.elapsed_ms,
        "mechanism": iso.mechanism,
    }
