"""Tiered memory planner: splits dense and MoE models across GPU VRAM, system RAM, and SSD mmap."""

from __future__ import annotations

from dataclasses import asdict, dataclass

from vulcaris.hardware import HardwareProfile
from vulcaris.models import ModelSpec
from vulcaris.runtime_profiles import DEFAULT_RUNTIME_PROFILE, RUNTIME_PROFILES

PLACEMENT_RANK = {
    "gpu_only": 4,
    "hybrid_gpu_ram": 3,
    "cpu_ram": 2,
    "tiered_gpu_ram_ssd": 1,
    "insufficient": 0,
}

_KV_FACTORS: dict[str, float] = {
    "f16": 1.0,
    "q8_0": 0.55,
    "q4_0": 0.32,
}

# Raised batch/ubatch for RAM-spilling hybrid placements doubles prompt processing
# speed on MoE and +70% on dense partial offload, costing ~0.21-0.48 GiB compute VRAM.
HYBRID_BATCH_SIZE = 2048
HYBRID_BATCH_VRAM_GB = 0.50
# RAM left free after pinning MoE experts: the larger of a fixed amount and a share of total RAM.
PINNED_RAM_SPARE_GB = 4.0
PINNED_RAM_SPARE_SHARE = 0.15
# Free GPU memory kept when experts fill a single CUDA card. Windows moves allocations past the
# card's capacity into shared system memory without an error, and prompt processing then runs
# 3-20x slower. 0.5 GiB spilled on the test PC when other apps' GPU use grew after launch.
MOE_FREE_MARGIN_GB = 0.9


@dataclass
class ExecutionPlan:
    model_id: str
    model_name: str
    total_required_gb: float
    kv_cache_gb: float
    kv_quant: str
    gpu_layers: int
    total_layers: int
    vram_allocated_gb: float
    ram_allocated_gb: float
    ssd_mmap_gb: float
    use_mmap: bool
    flash_attn: bool
    moe_offload_pattern: str | None
    recommended_context: int
    tier_mode: str  # "gpu_only", "hybrid_gpu_ram", "tiered_gpu_ram_ssd", "cpu_ram", "insufficient"
    fit_label: str
    estimated_speed: str
    notes: str
    llama_server_args: list[str]
    reserve_gb: float = 0.0
    batch_size: int | None = None
    ubatch_size: int | None = None
    placement_advice: str = ""
    # Independent engine slots. Each slot keeps the full context of recommended_context.
    parallel_slots: int = 1
    parallel_note: str = ""
    # RAM-resident MoE experts are copied into pinned memory (--load-mode none) instead of mapped.
    pinned_experts: bool = False

    def to_dict(self) -> dict:
        return asdict(self)


def _expert_window(sizes: list[float], budget: float) -> tuple[int, int, float, int]:
    """Maximize resident expert blocks with a single contiguous GPU interval."""
    first = end = left = count = best_count = 0
    used = best = 0.0
    for right, size in enumerate(sizes, 1):
        used += size
        count += size > 0
        while left < right and used > budget:
            used -= sizes[left]
            count -= sizes[left] > 0
            left += 1
        if count > best_count:
            first, end, best, best_count = left, right, used, count
    return first, end, best, best_count


def _build_moe_offload_pattern(cpu_blocks: list[str], total_layers: int) -> str:
    """Match only routed experts in blocks assigned to RAM."""
    if len(cpu_blocks) == total_layers:
        return r"\.ffn_.*_exps\.=CPU"
    if not cpu_blocks:
        return ""
    joined = "|".join(cpu_blocks)
    return rf"blk\.({joined})\.ffn_.*_exps\.=CPU"


def _supports_flash(hw: HardwareProfile, model: ModelSpec) -> bool:
    if hw.gpu_backend == "vulkan":
        if not (model.head_count and model.embedding_length):
            return False
        dim, remainder = divmod(model.embedding_length, model.head_count)
        if remainder:
            return False
        key = model.attention_key_length or dim
        value = model.attention_value_length or dim
        return key == value and key in (64, 128)
    return hw.gpu_backend in ("cuda", "metal", "rocm")


def plan_execution(
    model: ModelSpec,
    hw: HardwareProfile,
    context_length: int | None = None,
    kv_quant: str = "q8_0",
    gpu_layers_override: int | None = None,
    force_full_moe_cpu: bool = False,
    reserve_gb: float = 0.0,
    *,
    moe_limit_gb: float | None = None,
    adaptive_batch: bool = True,
    parallel_slots: int = 1,
) -> ExecutionPlan:
    """Compute an optimal GPU + RAM + SSD memory plan (with MoE tensor offloading when applicable)."""
    kv_q = kv_quant if kv_quant in _KV_FACTORS else "q8_0"
    if hw.gpu_backend == "vulkan" and not _supports_flash(hw, model):
        kv_q = "f16"
    ctx = max(1, min(context_length or 8192, model.context_length))
    if parallel_slots not in (1, 2, 4):
        raise ValueError("Parallel requests must be 1, 2 or 4.")
    if model.head_count and model.head_count_kv and model.embedding_length:
        head_dim = max(64, model.embedding_length // max(1, model.head_count))
        bytes_per_elem = 2.0 * _KV_FACTORS[kv_q]
        key_dim = model.attention_key_length or head_dim
        value_dim = model.attention_value_length or head_dim
        kv_bytes = model.layers * model.head_count_kv * (key_dim + value_dim) * ctx * bytes_per_elem * parallel_slots
        kv_cache_gb = round(0.35 + kv_bytes / (1024**3), 2)
    else:
        scale = max(0.5, model.size_gb / 10.0)
        kv_cache_gb = round((0.45 + (ctx / 8192.0) * 0.95 * scale * parallel_slots) * _KV_FACTORS[kv_q], 2)
    projector_gb = model.mmproj_size_gb or (model.scratch_gb if model.mmproj_filename else 0.0)
    runtime_gb = kv_cache_gb + projector_gb
    total_required = round(model.size_gb + runtime_gb, 2)

    # Use actually free VRAM (when reported by nvidia-smi) to prevent silent Windows WDDM PCIe thrashing
    if hw.gpus:
        free_vram = sum(g.vram_free_gb for g in hw.gpus)
        effective_vram = min(hw.gpu_vram_gb - 1.2, max(0.0, free_vram - 0.8))
    else:
        effective_vram = hw.gpu_vram_gb - 1.2
    if not 0 <= reserve_gb <= 1024:
        raise ValueError("GPU memory reserve must be between 0 and 1024 GiB.")
    if reserve_gb:
        free = free_vram if hw.gpus else hw.gpu_vram_gb
        effective_vram = min(effective_vram, free - reserve_gb - 0.8)
    usable_vram = max(0.0, effective_vram) if hw.gpu_vram_gb >= 2.0 else 0.0
    usable_ram = max(0.0, hw.ram_available_gb - 1.5)
    shared_gpu = any(g.shared_memory for g in hw.gpus)
    if shared_gpu:
        usable_vram = min(usable_vram, usable_ram)
    usable_ssd = max(0.0, hw.disk_free_gb - 5.0)

    moe_pattern: str | None = None
    # Installed GGUFs provide actual routed expert sizes, including mixed quantization
    # and layers without experts. The catalog can still estimate before download.
    expert_sizes = [size / (1024**3) for size in model.routed_expert_bytes]
    expert_total = sum(expert_sizes)
    measured = len(expert_sizes) == model.layers and 0 < expert_total < model.size_gb
    if not measured:
        expert_total = model.size_gb * 0.88
        expert_sizes = [expert_total / max(1, model.layers)] * model.layers
    shared_attn_gb = model.size_gb - expert_total
    # llama.cpp keeps input embeddings on the host even with -ngl 999.
    if measured and hw.gpu_backend == "cuda":
        shared_attn_gb -= min(shared_attn_gb, max(0, model.input_embedding_bytes) / 2**30)
    base_gpu_gb = shared_attn_gb + runtime_gb
    moe_budget = usable_vram
    measured_cuda = (measured and hw.gpu_backend == "cuda" and model.input_embedding_bytes > 0
                     and model.head_count and model.head_count_kv and model.embedding_length)
    # With exact tensor sizes and a separately budgeted compute buffer, keep
    # MOE_FREE_MARGIN_GB free on a single CUDA card. Preserve explicit reserves and the
    # total-memory guard, and never apply this to full-GPU admission.
    if measured_cuda and len(hw.gpus) == 1 and not reserve_gb:
        moe_budget = min(hw.gpu_vram_gb - 1.2, free_vram - MOE_FREE_MARGIN_GB)

    if model.is_moe and moe_limit_gb is not None:
        usable_vram = min(usable_vram, moe_limit_gb)
        moe_budget = min(moe_budget, moe_limit_gb)

    # 1. Allocate hot tensors/layers to GPU VRAM first
    batch_size: int | None = None
    ubatch_size: int | None = None
    batch_vram_gb = 0.0
    target_batch = min(HYBRID_BATCH_SIZE, ctx)
    extra_batch_vram = (
        round(HYBRID_BATCH_VRAM_GB * (target_batch / HYBRID_BATCH_SIZE), 2)
        if target_batch > 512
        else 0.0
    )

    if usable_vram <= 0.0 or (gpu_layers_override is not None and gpu_layers_override <= 0):
        gpu_layers = 0
        vram_alloc = 0.0
    elif total_required <= usable_vram and gpu_layers_override is None and not force_full_moe_cpu:
        gpu_layers = model.layers
        vram_alloc = total_required
    elif model.is_moe and usable_vram >= max(3.0, base_gpu_gb) and gpu_layers_override is None:
        # Keep attention, shared weights and the KV cache on GPU; fill the remaining
        # VRAM with whole layers of routed experts.
        # With measured CUDA tensors the 0.35 GiB runtime allowance already
        # covers part of the compute buffer. Budget the larger of the two.
        batch_cost = extra_batch_vram
        if measured_cuda:
            batch_cost = max(0.0, extra_batch_vram - 0.35)
        if extra_batch_vram > 0.0 and moe_budget >= base_gpu_gb + batch_cost:
            batch_size = target_batch
            ubatch_size = target_batch
            batch_vram_gb = batch_cost
        gpu_used_gb = base_gpu_gb + batch_vram_gb
        first = end = 0
        if not force_full_moe_cpu:
            first, end, best, count = _expert_window(expert_sizes, moe_budget - gpu_used_gb)
            # Keep the logical batch. A smaller CUDA compute buffer is worth
            # splitting prompt work only if it buys another whole expert block.
            pressure = reserve_gb > 0 or moe_limit_gb is not None or usable_ram < model.size_gb
            if (pressure and adaptive_batch and measured_cuda and len(hw.gpus) == 1 and not shared_gpu
                    and batch_vram_gb > 0 and target_batch > 1024):
                compact = _expert_window(expert_sizes, moe_budget - base_gpu_gb)
                if compact[3] > count:
                    first, end, best, count = compact
                    ubatch_size = 1024
                    batch_vram_gb = 0.0
                    gpu_used_gb = base_gpu_gb
            gpu_used_gb += best
        vram_alloc = round(min(moe_budget, gpu_used_gb), 2)
        gpu_layers = model.layers
        cpu_blocks = [str(i) for i in range(model.layers) if not first <= i < end]
        moe_pattern = _build_moe_offload_pattern(cpu_blocks, model.layers) or None
    else:
        gb_per_layer = model.size_gb / max(1, model.layers)
        if gpu_layers_override is not None:
            gpu_layers = max(0, min(model.layers, gpu_layers_override))
            if 0 < gpu_layers < model.layers and extra_batch_vram > 0.0 and usable_vram >= runtime_gb + extra_batch_vram:
                batch_size = target_batch
                ubatch_size = target_batch
                batch_vram_gb = extra_batch_vram
        else:
            if extra_batch_vram > 0.0 and usable_vram - runtime_gb - extra_batch_vram >= gb_per_layer:
                batch_size = target_batch
                ubatch_size = target_batch
                batch_vram_gb = extra_batch_vram
            layer_budget = max(0.0, usable_vram - runtime_gb - batch_vram_gb)
            gpu_layers = min(model.layers, int(layer_budget / gb_per_layer))
        vram_alloc = round(
            min(usable_vram, gpu_layers * gb_per_layer + (runtime_gb + batch_vram_gb if gpu_layers > 0 else 0.0)),
            2,
        )

    if hw.gpu_backend == "vulkan" and not gpu_layers and kv_q != "f16":
        return plan_execution(model, hw, ctx, "f16", gpu_layers_override, force_full_moe_cpu, reserve_gb,
                              moe_limit_gb=moe_limit_gb, adaptive_batch=adaptive_batch, parallel_slots=parallel_slots)
    if batch_vram_gb > 0.0:
        total_required = round(total_required + batch_vram_gb, 2)
    remaining_gb = round(max(0.0, total_required - vram_alloc), 2)

    # 2. Spill remaining tensors into system RAM
    if hw.gpu_backend == "metal" or shared_gpu:
        usable_ram = max(0.0, usable_ram - vram_alloc)
    ram_alloc = round(min(remaining_gb, usable_ram), 2)
    remaining_after_ram = round(max(0.0, remaining_gb - ram_alloc), 2)

    # 3. Spill cold weights to SSD via OS memory-mapping (mmap)
    ssd_mmap = round(remaining_after_ram, 2)
    use_mmap = ssd_mmap > 0.0 or ram_alloc > 0.0
    # Copying RAM-resident experts into pinned memory, instead of mapping the file, lets the GPU
    # read them directly during prompt processing (about 30% faster prefill on the test PC, same
    # weights). Pinned memory cannot be paged out, so require generous RAM left over.
    pinned_experts = bool(
        model.is_moe and moe_pattern and hw.gpu_backend == "cuda" and not shared_gpu
        and ssd_mmap == 0.0 and ram_alloc > 0.0
        and usable_ram - ram_alloc >= max(PINNED_RAM_SPARE_GB, PINNED_RAM_SPARE_SHARE * hw.ram_total_gb)
    )
    if pinned_experts:
        use_mmap = False
    flash_attn = _supports_flash(hw, model) and gpu_layers > 0

    if ssd_mmap > usable_ssd:
        tier_mode = "insufficient"
        fit_label = "Insufficient Storage"
        estimated_speed = "N/A"
        notes = (
            f"Needs {ssd_mmap:.1f} GB of free SSD space for weight streaming, "
            f"but only {usable_ssd:.1f} GB is safely available."
        )
    elif gpu_layers == model.layers and not moe_pattern and ram_alloc == 0.0 and ssd_mmap == 0.0:
        tier_mode = "gpu_only"
        fit_label = "Optimal (Full GPU)"
        estimated_speed = "40–95 tok/s"
        notes = f"All {model.layers} layers and {ctx} ctx KV cache ({kv_q}) fit in GPU VRAM."
    elif moe_pattern and ssd_mmap == 0.0:
        tier_mode = "hybrid_gpu_ram"
        fit_label = "MoE Hybrid (GPU + RAM)"
        estimated_speed = "25–60 tok/s"
        resident = sum(size > 0 for size in expert_sizes[first:end])
        blocks = sum(size > 0 for size in expert_sizes)
        notes = (
            f"Attention and {resident} of {blocks} expert blocks run on {hw.gpu_name}. "
            f"The CPU handles the rest. Estimated use: {vram_alloc:.2f} GiB GPU and {ram_alloc:.2f} GiB RAM."
        )
        if ubatch_size != batch_size:
            notes += " Smaller prompt batches keep more experts on the GPU. Long prompts may take longer."
        if pinned_experts:
            notes += " Experts in RAM are loaded into pinned memory so long prompts process faster."
    elif gpu_layers > 0 and ssd_mmap == 0.0:
        tier_mode = "hybrid_gpu_ram"
        fit_label = "Hybrid (GPU + RAM)"
        # Dense decode streams weights once per token. Approximate serial
        # CPU/GPU time using effective bandwidth ranges in GiB/s.
        cpu_weights = model.size_gb * (1 - gpu_layers / model.layers)
        gpu_weights = model.size_gb - cpu_weights
        low = 1 / (cpu_weights / 12 + gpu_weights / (12 if shared_gpu else 80))
        high = 1 / (cpu_weights / 40 + gpu_weights / (40 if shared_gpu else 240))
        estimated_speed = f"{low:.1f}–{high:.1f} tok/s"
        notes = (
            f"Offloads {gpu_layers}/{model.layers} layers to {hw.gpu_name} "
            f"and keeps {ram_alloc:.1f} GB in system RAM."
        )
    elif gpu_layers == 0 and ssd_mmap == 0.0:
        tier_mode = "cpu_ram"
        fit_label = "CPU + RAM"
        estimated_speed = "4–14 tok/s"
        notes = "Runs entirely in system RAM using multi-threaded CPU kernels."
    else:
        tier_mode = "tiered_gpu_ram_ssd"
        fit_label = "Tiered (GPU + RAM + SSD)"
        estimated_speed = "1.5–6 tok/s"
        notes = (
            f"Exceeds VRAM + RAM; streams {ssd_mmap:.1f} GB of cold weights from SSD via mmap "
            f"while keeping hot tensors in GPU ({vram_alloc:.1f} GB) and RAM ({ram_alloc:.1f} GB)."
        )

    model_arg = model.local_path or f"<models_dir>/{model.default_filename}"
    ngl_arg = "999" if gpu_layers >= model.layers else str(gpu_layers)
    threads = (
        hw.cpu_physical_cores
        if hw.cpu_physical_cores is not None and hw.cpu_physical_cores > 0
        else max(1, hw.cpu_cores // 2)
    )
    llama_args = [
        "llama-server",
        "-m",
        model_arg,
        "--alias",
        model.id,
        "--host",
        "127.0.0.1",
        "--port",
        "4142",
        "-c",
        str(ctx * parallel_slots),
        "-np",
        str(parallel_slots),
        "--cache-reuse",
        "256",
        "-ngl",
        ngl_arg,
        "-t",
        str(threads),
        "--cache-type-k",
        kv_q,
        "--cache-type-v",
        kv_q,
        "--jinja",
        "--no-ui",
    ]
    if gpu_layers == 0 and projector_gb:
        llama_args.append("--no-mmproj-offload")
    if hw.gpu_backend == "rocm" and gpu_layers > 0 and len(hw.gpus) == 1:
        # b13171 hides GPU layer offload at its default log verbosity (3).
        llama_args.extend(["--device", f"ROCm{hw.gpus[0].index}", "--log-verbosity", "4"])
    if flash_attn:
        # FP16 permits the Vulkan runtime to fall back on older drivers.
        mode = "auto" if hw.gpu_backend == "vulkan" and kv_q == "f16" else "on"
        llama_args.extend(["-fa", mode])
    if batch_size and ubatch_size:
        llama_args.extend(["-b", str(batch_size), "-ub", str(ubatch_size)])
    if moe_pattern:
        llama_args.extend(["-ot", moe_pattern])
    if pinned_experts:
        llama_args.extend(["--load-mode", "none"])

    return ExecutionPlan(
        model_id=model.id,
        model_name=model.name,
        total_required_gb=total_required,
        kv_cache_gb=kv_cache_gb,
        kv_quant=kv_q,
        gpu_layers=gpu_layers,
        reserve_gb=reserve_gb,
        total_layers=model.layers,
        vram_allocated_gb=vram_alloc,
        ram_allocated_gb=ram_alloc,
        ssd_mmap_gb=ssd_mmap,
        use_mmap=use_mmap,
        flash_attn=flash_attn,
        moe_offload_pattern=moe_pattern,
        recommended_context=ctx,
        tier_mode=tier_mode,
        fit_label=fit_label,
        estimated_speed=estimated_speed,
        notes=notes,
        llama_server_args=llama_args,
        batch_size=batch_size,
        ubatch_size=ubatch_size,
        parallel_slots=parallel_slots,
        pinned_experts=pinned_experts,
    )


PARALLEL_CHOICES = ("auto", "1", "2", "4")


def choose_parallel(base: ExecutionPlan, requested: str, make) -> ExecutionPlan:
    """Add engine slots only when every request keeps the same context, cache and placement.

    ``make(slots)`` re-plans with the same inputs. Automatic mode adds a second slot only when the
    whole model stays on the GPU. More slots never take layers or context from a single request.
    """
    requested = str(requested)
    if requested not in PARALLEL_CHOICES:
        raise ValueError("Parallel requests must be Auto, 1, 2 or 4.")
    if requested == "1":
        return base
    if requested == "auto" and base.tier_mode != "gpu_only":
        base.parallel_note = "One request at a time. Parallel requests need the whole model on the GPU."
        return base
    for slots in ((2,) if requested == "auto" else tuple(n for n in (4, 2) if n <= int(requested))):
        plan = make(slots)
        if (plan.tier_mode == base.tier_mode and plan.gpu_layers == base.gpu_layers
                and plan.recommended_context == base.recommended_context and plan.kv_quant == base.kv_quant
                and plan.ssd_mmap_gb <= base.ssd_mmap_gb and plan.moe_offload_pattern == base.moe_offload_pattern):
            extra = max(0.0, plan.kv_cache_gb - base.kv_cache_gb)
            plan.parallel_note = (f"{slots} requests can run at once, each with {plan.recommended_context:,} tokens "
                                  f"of context. Uses about {extra:.1f} GiB more memory.")
            plan.placement_advice = base.placement_advice
            return plan
    base.parallel_note = "One request at a time. More would take memory from this model's context or GPU layers."
    return base


def plan_with_profile(
    model: ModelSpec, hw: HardwareProfile, profile: str, **settings,
) -> ExecutionPlan:
    """Apply a preset, retaining FP16 on backends without supported quantized KV."""
    precision = RUNTIME_PROFILES[profile]
    plan = plan_execution(model, hw, kv_quant=precision, **settings)
    if precision != "f16" and not plan.flash_attn:
        plan = plan_execution(model, hw, kv_quant="f16", **settings)
    return plan


def plan_automatic(
    model: ModelSpec,
    hw: HardwareProfile,
    *,
    context_limit: int | None = None,
    kv_quant: str | None = None,
    runtime_profile: str | None = None,
    reserve_gb: float = 0.0,
    parallel_slots: int = 1,
) -> ExecutionPlan:
    """Prefer GPU residency, then keep the largest practical context within that tier."""
    ceiling = max(1, min(context_limit or model.default_context, model.context_length))
    contexts = [ceiling] + [size for size in (16384, 8192, 4096, 2048) if size < ceiling]
    quantized_cache = _supports_flash(hw, model)
    if runtime_profile or kv_quant:
        precisions = (kv_quant or RUNTIME_PROFILES[runtime_profile],)
    else:
        precisions = ("q8_0", "q4_0", "f16") if quantized_cache else ("f16",)
    best = None
    best_rank = -1
    for context in contexts:
        for precision in precisions:
            if runtime_profile and kv_quant is None:
                plan = plan_with_profile(model, hw, runtime_profile, context_length=context, reserve_gb=reserve_gb,
                                         parallel_slots=parallel_slots)
            else:
                plan = plan_execution(model, hw, context_length=context, kv_quant=precision, reserve_gb=reserve_gb,
                                      parallel_slots=parallel_slots)
            if runtime_profile is None and kv_quant is None and precision != "f16" and not plan.flash_attn:
                continue
            # Dense CPU layers participate in every decoded token. Keep explicit context,
            # precision and reserve choices intact. Do not extrapolate this to routed experts.
            if (plan.tier_mode == "hybrid_gpu_ram" and not model.is_moe and not model.mmproj_filename
                    and hw.gpu_backend == "cuda" and not any(g.shared_memory for g in hw.gpus)):
                plan.placement_advice = (
                    f"The CPU handles {model.layers - plan.gpu_layers} of {model.layers} layers for every token. "
                    "Replies may take longer. Try a smaller model to keep all layers on the GPU.")
                if context_limit is None and runtime_profile == DEFAULT_RUNTIME_PROFILE:
                    for shorter in contexts[1:]:
                        if shorter < max(4096, (ceiling + 1) // 2):
                            break
                        alternative = plan_execution(model, hw, context_length=shorter,
                                                     kv_quant=plan.kv_quant, reserve_gb=reserve_gb,
                                                     parallel_slots=parallel_slots)
                        if alternative.tier_mode == "gpu_only" and alternative.kv_quant == plan.kv_quant:
                            alternative.placement_advice = (
                                f"Using {shorter:,} instead of {ceiling:,} context tokens keeps all layers on "
                                "the GPU and can reduce reply time. Longer chats may need a larger context and CPU support.")
                            return alternative
            rank = PLACEMENT_RANK[plan.tier_mode]
            if rank == PLACEMENT_RANK["gpu_only"] or (
                runtime_profile == DEFAULT_RUNTIME_PROFILE and rank >= PLACEMENT_RANK["cpu_ram"]
            ):
                if (plan.tier_mode == "gpu_only" and plan.kv_quant in ("q4_0", "q8_0")
                        and context > 8192 and runtime_profile is None and kv_quant is None):
                    suffix = (
                        f" All layers are estimated to fit on the GPU at {context:,} tokens using {plan.kv_quant.upper()} "
                        "KV cache. Quantized cache reduces precision; keep the longer context only when "
                        "the task needs it."
                    )
                    plan.placement_advice = (plan.placement_advice + suffix).strip()
                return plan
            if rank > best_rank:
                best, best_rank = plan, rank
    assert best is not None
    return best


def plan_workload(model: ModelSpec, hw: HardwareProfile, required: int, *,
                  runtime_profile: str = DEFAULT_RUNTIME_PROFILE,
                  kv_quant: str | None = None, reserve_gb: float = 0.0) -> ExecutionPlan:
    """Keep the entire request. Prefer extra headroom unless it costs placement."""
    if not 0 < required <= model.context_length:
        raise ValueError("Input and answer exceed this model's context limit.")
    compact = min(model.context_length, max(2048, (required + 511) // 512 * 512))
    roomy = min(model.context_length, 1 << (compact - 1).bit_length()) if compact < 32768 else compact

    def estimate(size):
        if kv_quant:
            return plan_execution(model, hw, context_length=size, kv_quant=kv_quant, reserve_gb=reserve_gb)
        return plan_with_profile(model, hw, runtime_profile, context_length=size, reserve_gb=reserve_gb)

    plan = estimate(roomy)
    reason = ""
    if compact < roomy and plan.tier_mode != "gpu_only":
        smaller = estimate(compact)
        gain = smaller.gpu_layers - plan.gpu_layers
        if (PLACEMENT_RANK[smaller.tier_mode] > PLACEMENT_RANK[plan.tier_mode]
                or (smaller.tier_mode == plan.tier_mode == "hybrid_gpu_ram"
                    and gain > 0 and not model.is_moe)):
            reason = f" At {roomy:,} tokens, the estimate is {plan.fit_label} with {plan.gpu_layers} GPU layers."
            plan = smaller
    plan.placement_advice = (
        f"Estimate for {required:,} input and answer tokens together. "
        f"Room for {plan.recommended_context - required:,} additional tokens. "
        f"{plan.gpu_layers}/{model.layers} layers on GPU." + reason
    )
    return plan
