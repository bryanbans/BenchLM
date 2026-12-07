"""Authoritative compatibility manifest loader & deterministic first-run recommender."""

from __future__ import annotations

from dataclasses import asdict, dataclass
from typing import Any

from benchlm.hardware import HardwareProfile
from benchlm.models import ModelSpec, load_catalog, load_manifest_raw
from benchlm.planner import ExecutionPlan, plan_execution

_TIER_RANK = {
    "gpu_only": 4,
    "hybrid_gpu_ram": 3,
    "cpu_ram": 2,
    "tiered_gpu_ram_ssd": 1,
    "insufficient": 0,
}

_SUPPORT_RANK = {
    "tested": 3,
    "packaged": 2,
    "experimental": 1,
}


@dataclass
class Recommendation:
    workload: str
    schema_version: str
    model: dict[str, Any]
    plan: dict[str, Any]
    support_tier: str
    download_gb: float
    scratch_gb: float
    total_disk_needed_gb: float
    rationale: str

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def load_manifest() -> dict[str, Any]:
    return load_manifest_raw()


def recommend_for_hardware(
    hw: HardwareProfile,
    workload: str = "coding",
    kv_quant: str = "q8_0",
) -> Recommendation:
    """Resolve a single deterministic model + context recommendation shared by CLI and Desktop UI."""
    raw = load_manifest_raw()
    wl = workload.lower() if workload.lower() in ("chat", "coding", "vision") else "coding"

    candidates: list[tuple[tuple[int, int, float], ModelSpec, ExecutionPlan, str]] = []
    for spec in load_catalog():
        if wl not in spec.capabilities:
            continue
        plan = plan_execution(spec, hw, context_length=spec.default_context, kv_quant=kv_quant)
        support_tier = spec.support.get(hw.gpu_backend, "experimental")
        tier_score = _TIER_RANK.get(plan.tier_mode, 0)
        supp_score = _SUPPORT_RANK.get(support_tier, 0)
        score = (tier_score, supp_score, spec.size_gb if tier_score >= 3 else -spec.size_gb)
        candidates.append((score, spec, plan, support_tier))

    if not candidates:
        raise ValueError(f"No manifest models match workload '{wl}'")

    candidates.sort(key=lambda item: item[0], reverse=True)
    _, best_spec, best_plan, support_tier = candidates[0]

    total_disk = round(best_spec.size_gb + best_spec.scratch_gb, 2)
    rationale = (
        f"Selected {best_spec.name} for {wl} on {hw.gpu_name} ({hw.gpu_vram_gb:.1f} GB VRAM, "
        f"{hw.ram_available_gb:.1f} GB free RAM): {best_plan.fit_label} at {best_plan.recommended_context} "
        f"context ({support_tier} on {hw.gpu_backend})."
    )

    return Recommendation(
        workload=wl,
        schema_version=str(raw.get("schema_version", "1.0.0")),
        model=best_spec.to_dict(),
        plan=best_plan.to_dict(),
        support_tier=support_tier,
        download_gb=best_spec.size_gb,
        scratch_gb=best_spec.scratch_gb,
        total_disk_needed_gb=total_disk,
        rationale=rationale,
    )
