"""Plain-language reasons for a setup recommendation.

Everything here explains an estimate: file sizes, detected memory and the placement plan.
Nothing in this module may describe what a model can do well. That needs a scored check.
"""

from __future__ import annotations

import re
from typing import Any

from vulcaris.planner import PLACEMENT_RANK

TASKS = {"chat": "everyday chat", "coding": "coding", "vision": "images"}


def _gib(value: float) -> str:
    return f"{value:.1f}".rstrip("0").rstrip(".") + " GiB"


def _gb(value: float) -> str:
    return f"{value:.2f}".rstrip("0").rstrip(".") + " GB"


def _ctx(tokens: int) -> str:
    return f"{tokens // 1024}K" if tokens >= 1024 and tokens % 1024 == 0 else f"{tokens:,}"


def unknown_readings(hw) -> list[str]:
    """Readings that came back empty. Zero here means unknown, never none."""
    missing = []
    if hw.ram_available_gb <= 0 or hw.ram_total_gb <= 0:
        missing.append("Available system memory could not be read.")
    if hw.gpus and all(g.vram_total_gb <= 0 for g in hw.gpus):
        missing.append("Graphics memory could not be read, so the plan assumes none.")
    if hw.disk_free_gb <= 0:
        missing.append("Free storage could not be read or the drive is full.")
    return missing


def _size(spec) -> float | None:
    match = re.search(r"(\d+(?:\.\d+)?)\s*B", spec.parameters or "", re.I)
    return float(match.group(1)) if match else None


def _constraint(hw, spec, plan, *, can_start: bool, supported: bool, total_disk: float,
                reserve_gb: float) -> dict[str, str]:
    if not supported:
        return {"kind": "engine", "text": f"Not yet supported on the {hw.gpu_backend.upper()} engine. "
                "Choose a model marked supported, or install it manually from Models in Power."}
    if total_disk > hw.disk_free_gb:
        return {"kind": "storage", "text": f"Needs {_gb(total_disk)} of free storage. "
                f"{_gib(max(0.0, hw.disk_free_gb))} is available. Free space or choose a smaller model."}
    if plan.tier_mode == "insufficient":
        return {"kind": "memory", "text": f"Needs about {_gib(plan.total_required_gb)} of memory. "
                f"This PC has {_gib(max(0.0, hw.ram_available_gb))} of free system memory"
                + (f" and {_gib(hw.gpu_vram_gb)} of graphics memory." if hw.gpu_vram_gb > 0 else ".")}
    reserve = f" after keeping {_gib(reserve_gb)} free for other apps" if reserve_gb > 0 else ""
    if hw.gpu_vram_gb <= 0 or plan.tier_mode == "cpu_ram":
        source = "No usable graphics memory was found" if hw.gpu_vram_gb <= 0 else "The model does not fit in graphics memory"
        return {"kind": "cpu", "text": f"{source}, so it runs on the processor using about "
                f"{_gib(plan.ram_allocated_gb)} of system memory{reserve}. Replies are slower than on a GPU."}
    if plan.tier_mode == "gpu_only":
        left = max(0.0, hw.gpu_vram_gb - plan.vram_allocated_gb)
        kept = f", including the {_gib(reserve_gb)} you reserved" if reserve_gb > 0 else ""
        return {"kind": "graphics", "text": f"Uses about {_gib(plan.vram_allocated_gb)} of "
                f"{_gib(hw.gpu_vram_gb)} graphics memory, leaving about {_gib(left)} for other apps{kept}."}
    if plan.tier_mode == "tiered_gpu_ram_ssd":
        return {"kind": "memory", "text": f"Part of the model ({_gib(plan.ssd_mmap_gb)}) would be read from disk. "
                "Expect slow replies. A smaller model is usually a better start."}
    return {"kind": "graphics", "text": f"Graphics memory is the limit: about {_gib(plan.vram_allocated_gb)} "
            f"runs on the GPU and {_gib(plan.ram_allocated_gb)} in system memory{reserve}, which is slower."}


def _reason(wl, spec, plan, *, installed: bool, can_start: bool, explicit: bool) -> str:
    task = TASKS.get(wl, wl)
    if not can_start:
        return f"{spec.name} cannot start on this PC as it is. See what is missing below."
    lead = "You chose " + spec.name if explicit else spec.name + " is suggested for " + task
    if plan.tier_mode == "gpu_only":
        where = "fits entirely in graphics memory, the fastest placement on this PC"
    elif plan.tier_mode == "hybrid_gpu_ram" and spec.is_moe:
        where = ("shares graphics and system memory. It is a mixture-of-experts model, "
                 "so only part of it works on each word")
    elif plan.tier_mode == "hybrid_gpu_ram":
        where = "fits by sharing graphics and system memory"
    elif plan.tier_mode == "cpu_ram":
        where = "runs on the processor and system memory"
    else:
        where = "fits only by reading part of the model from disk"
    text = f"{lead}. It {where}, with room for {_ctx(plan.recommended_context)} tokens of conversation."
    if installed:
        text += " It is already installed, so nothing needs to download."
    return text


def _alternative(best, others) -> dict[str, Any] | None:
    """One startable alternative in the other direction: lighter if possible, otherwise larger."""
    _, spec, plan, _, installed, _, download_gb, _ = best
    usable = [c for c in others if c[5] and c[1].id != spec.id]
    if not usable:
        return None
    lighter = [c for c in usable if c[2].total_required_gb < plan.total_required_gb - 0.25]
    larger = [c for c in usable if c[2].total_required_gb > plan.total_required_gb + 0.25]
    pool, direction = (lighter, "lighter") if lighter else (larger, "larger")
    if not pool:
        return None
    _, alt, alt_plan, _, alt_installed, _, alt_download, _ = max(pool, key=lambda c: c[0])
    a, b = _size(alt), _size(spec)
    sizes = f" ({alt.parameters} instead of {spec.parameters})" if a and b and a != b else ""
    if direction == "lighter":
        trade = (f"{'Smaller' + sizes + '. ' if sizes else ''}Uses about {_gib(alt_plan.total_required_gb)} "
                 f"instead of {_gib(plan.total_required_gb)}, leaving more memory for other apps")
    else:
        trade = (f"Larger{sizes}. Needs about {_gib(alt_plan.total_required_gb)} instead of "
                 f"{_gib(plan.total_required_gb)}")
    if alt_plan.tier_mode != plan.tier_mode:
        trade += f", placed as {alt_plan.fit_label}"
    if alt_plan.recommended_context != plan.recommended_context:
        trade += f", with {_ctx(alt_plan.recommended_context)} instead of {_ctx(plan.recommended_context)} tokens of context"
    trade += "."
    if alt_installed and not installed:
        trade += " Already installed."
    elif alt_download:
        trade += f" Download {_gb(alt_download)}."
    trade += " Neither has been checked on your tasks yet."
    return {"model_id": alt.id, "name": alt.name, "direction": direction, "trade_off": trade,
            "installed": alt_installed, "download_gb": alt_download,
            "memory_gb": round(alt_plan.total_required_gb, 2), "context": alt_plan.recommended_context}


def explain(hw, wl, best, others=(), *, reserve_gb: float = 0.0, explicit: bool = False) -> dict[str, Any]:
    """best and others are recommender candidates:
    (score, spec, plan, support_tier, installed, can_start, download_gb, total_disk)."""
    _, spec, plan, support_tier, installed, can_start, _, total_disk = best
    supported = installed or support_tier != "experimental"
    return {
        "basis": "estimate",
        "basis_text": "Estimated from file size and detected memory. Not yet started or checked on this PC.",
        "reason": _reason(wl, spec, plan, installed=installed, can_start=can_start, explicit=explicit),
        "constraint": _constraint(hw, spec, plan, can_start=can_start, supported=supported,
                                  total_disk=total_disk, reserve_gb=reserve_gb),
        "alternative": None if explicit else _alternative(best, others),
        "unknown": unknown_readings(hw),
        "placement_rank": PLACEMENT_RANK[plan.tier_mode],
    }


def explain_measured(hw, spec, plan, preset: str, task: str) -> dict[str, Any]:
    return {
        "basis": "measured",
        "basis_text": f"Measured on this PC by Optimize My PC ({preset}). Short checks passed for {TASKS.get(task, task)}.",
        "reason": f"{spec.name} is installed and passed the short {TASKS.get(task, task)} checks with the "
                  f"{preset} settings on this PC.",
        "constraint": _constraint(hw, spec, plan, can_start=True, supported=True, total_disk=0, reserve_gb=plan.reserve_gb),
        "alternative": None,
        "unknown": unknown_readings(hw),
        "placement_rank": PLACEMENT_RANK[plan.tier_mode],
    }
