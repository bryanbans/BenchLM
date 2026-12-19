"""Hardware Finder: matches real measured profiles + clearly labeled estimates (including failed runs) to any PC."""

from __future__ import annotations

from dataclasses import replace
from pathlib import Path
from typing import Any

from vulcaris.cases import installation_id
from vulcaris.hardware import HardwareProfile
from vulcaris.models import load_catalog
from vulcaris.planner import plan_execution
from vulcaris.profiles import LaunchProfile, list_profiles


def _match_quality(profile: LaunchProfile, target_hw: HardwareProfile) -> tuple[str, int]:
    """Classify how closely a measured profile matches target hardware."""
    same_gpu = profile.gpu_name.strip().lower() == target_hw.gpu_name.strip().lower()
    vram_diff = abs(profile.gpu_vram_gb - target_hw.gpu_vram_gb)
    ram_diff = abs(profile.ram_total_gb - target_hw.ram_total_gb)

    if same_gpu and vram_diff <= 1.0 and ram_diff <= 4.0:
        if profile.backend_mode != "llama-server":
            return "Demo measurement", 3
        if profile.installation and profile.installation == installation_id():
            return "Measured on this PC", 4
        return "Matching hardware (origin unverified)", 3
    if vram_diff <= 2.0 and profile.gpu_backend == target_hw.gpu_backend:
        return "Close hardware match", 2
    return "Different hardware (reference)", 1


def _suggest_adjustment(plan_dict: dict[str, Any], model_size_gb: float, vram_gb: float) -> str | None:
    mode = plan_dict["tier_mode"]
    if mode == "insufficient":
        return "Free up SSD space or choose a smaller 7B–14B model."
    if mode == "tiered_gpu_ram_ssd":
        return (
            f"Model ({model_size_gb:.1f} GB) exceeds VRAM + RAM; SSD streaming will be slow. "
            "Switch to a 7B–14B model or Q4_0 KV cache at 4096 context for interactive speed."
        )
    if mode == "hybrid_gpu_ram" and not plan_dict.get("moe_offload_pattern") and vram_gb > 0:
        return "To increase speed, lower context to 4096 with Q4_0 KV cache or pick a model under your VRAM limit."
    return None


def query_hardware_finder(
    hw: HardwareProfile,
    vram_gb: float | None = None,
    ram_gb: float | None = None,
    workload: str = "all",
    context_length: int = 8192,
    kv_quant: str = "q8_0",
    profiles_root: Path | None = None,
) -> dict[str, Any]:
    """Return a unified Hardware Finder table combining measured profiles (including failures) and labeled estimates."""
    effective_hw = hw
    is_custom_query = False
    if vram_gb is not None or ram_gb is not None:
        is_custom_query = True
        new_vram = hw.gpu_vram_gb if vram_gb is None else max(0.0, float(vram_gb))
        new_ram = hw.ram_total_gb if ram_gb is None else max(4.0, float(ram_gb))
        effective_hw = replace(
            hw,
            gpu_name=f"Custom {new_vram:.0f} GB GPU" if vram_gb is not None else hw.gpu_name,
            gpu_vram_gb=new_vram,
            gpu_backend="cuda" if new_vram > 0 else "cpu",
            ram_total_gb=new_ram,
            ram_available_gb=round(new_ram * 0.78, 1),
            gpus=[],
        )

    all_profiles = list_profiles(base_dir=profiles_root)
    rows: list[dict[str, Any]] = []

    for spec in load_catalog():
        if workload != "all" and workload not in spec.capabilities:
            continue

        plan = plan_execution(spec, effective_hw, context_length=context_length, kv_quant=kv_quant)
        plan_dict = plan.to_dict()
        support_tier = spec.support.get(effective_hw.gpu_backend, "experimental")

        # Find best matching measured profile (including failed runs!)
        model_profiles = [p for p in all_profiles if p.model_id == spec.id]
        best_prof: LaunchProfile | None = None
        best_label = "Estimate (unmeasured)"
        best_rank = 0
        for p in model_profiles:
            lbl, rank = _match_quality(p, effective_hw)
            # Prefer real llama-server measurements over demo measurements
            score = rank * 10 + (5 if p.backend_mode == "llama-server" else 0)
            score += int(p.context_length == context_length and p.kv_quant == kv_quant)
            if score > best_rank:
                best_rank = score
                best_prof = p
                best_label = lbl

        if best_prof and not is_custom_query:
            evidence_source = best_label
            status = best_prof.status
            measured = {
                "context_length": best_prof.context_length,
                "kv_quant": best_prof.kv_quant,
                "cold_start_ms": best_prof.cold_start_ms,
                "cold_ttft_ms": best_prof.cold_ttft_ms,
                "cold_tok_per_sec": best_prof.cold_tok_per_sec,
                "warm_ttft_ms": best_prof.warm_ttft_ms,
                "warm_tok_per_sec": best_prof.warm_tok_per_sec,
                "peak_vram_gb": best_prof.peak_vram_gb,
                "peak_ram_gb": best_prof.peak_ram_gb,
                "recorded_at_utc": best_prof.recorded_at_utc,
                "backend_mode": best_prof.backend_mode,
                "failure_reason": best_prof.failure_reason,
                "recommended_adjustment": best_prof.recommended_adjustment,
            }
        else:
            evidence_source = best_label if (best_prof and best_rank >= 20) else "Estimate (unmeasured)"
            status = "failed" if plan.tier_mode == "insufficient" else "estimated"
            measured = None

        rows.append(
            {
                "model_id": spec.id,
                "model_name": spec.name,
                "parameters": spec.parameters,
                "quantization": spec.quantization,
                "is_moe": spec.is_moe,
                "capabilities": list(spec.capabilities),
                "download_gb": spec.size_gb,
                "total_disk_gb": round(spec.size_gb + spec.scratch_gb, 2),
                "support_tier": support_tier,
                "evidence_source": evidence_source,
                "status": status,
                "fit_label": plan.fit_label,
                "tier_mode": plan.tier_mode,
                "estimated_speed": plan.estimated_speed,
                "vram_gb": plan.vram_allocated_gb,
                "ram_gb": plan.ram_allocated_gb,
                "ssd_gb": plan.ssd_mmap_gb,
                "context_length": plan.recommended_context,
                "kv_quant": plan.kv_quant,
                "moe_offload_pattern": plan.moe_offload_pattern,
                "adjustment": (measured.get("recommended_adjustment") if measured else None)
                or _suggest_adjustment(plan_dict, spec.size_gb, effective_hw.gpu_vram_gb),
                "measured": measured,
            }
        )

    # Sort: measured passed first, then GPU-only, then MoE/Hybrid, then Tiered/Failed
    order = {"gpu_only": 0, "hybrid_gpu_ram": 1, "cpu_ram": 2, "tiered_gpu_ram_ssd": 3, "insufficient": 4}
    rows.sort(
        key=lambda r: (
            0 if (r["measured"] and r["status"] == "passed") else 1,
            order.get(r["tier_mode"], 9),
            -r["download_gb"] if r["tier_mode"] in ("gpu_only", "hybrid_gpu_ram") else r["download_gb"],
        )
    )

    return {
        "schema_version": "1.0.0",
        "target_hardware": {
            "gpu_name": effective_hw.gpu_name,
            "gpu_vram_gb": effective_hw.gpu_vram_gb,
            "gpu_backend": effective_hw.gpu_backend,
            "ram_total_gb": effective_hw.ram_total_gb,
            "os_name": effective_hw.os_name,
            "custom_query": is_custom_query,
        },
        "measured_profile_count": len(all_profiles),
        "rows": rows,
    }
