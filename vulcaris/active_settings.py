"""Describe the engine settings in effect, and whether each one can change answers."""

from __future__ import annotations

from typing import Any

FULL = "full_quality"      # Changes where or how fast work runs, not the model's math.
VARIES = "may_vary"        # Same precision, but exact wording can differ between runs.
REDUCED = "reduced"        # Lower numeric precision than the model file.
CHANGES = "changes_answers"  # A limit you chose that can change what the model answers.

EFFECT_LABELS = {
    FULL: "Full quality",
    VARIES: "Wording may vary",
    REDUCED: "Reduced precision",
    CHANGES: "Can change answers",
}

GUARANTEES = (
    "Vulcaris never skips experts or layers, changes your sampling settings or cuts replies short. "
    "Requests from your apps reach the model as sent. Studio chat adds only the assistant style you pick "
    "and, when sources are attached, citation instructions."
)

_CACHE = {"f16": ("FP16", FULL), "bf16": ("BF16", FULL), "f32": ("FP32", FULL),
          "q8_0": ("Q8_0", REDUCED), "q4_0": ("Q4_0", REDUCED), "q4_1": ("Q4_1", REDUCED),
          "q5_0": ("Q5_0", REDUCED), "q5_1": ("Q5_1", REDUCED), "iq4_nl": ("IQ4_NL", REDUCED)}


def reasoning_flags(choice: str | None) -> list[str]:
    """Engine flags for the saved reasoning choice. The default adds nothing, so the model decides."""
    if choice == "off":
        return ["--reasoning", "off"]
    if choice and choice.isdigit():
        return ["--reasoning-budget", choice]
    return []


def speculative_flags(choice: str | None) -> list[str]:
    """Engine flags for the saved speculative decoding choice. Off adds nothing."""
    if choice == "repeat":
        return ["--spec-type", "ngram-map-k"]
    return []


def _flags(cmd: list[str]) -> dict[str, list[str]]:
    found: dict[str, list[str]] = {}
    i = 1
    while i < len(cmd):
        arg = cmd[i]
        if arg.startswith("-") and not arg.lstrip("-").replace(".", "").isdigit():
            value = cmd[i + 1] if i + 1 < len(cmd) and not cmd[i + 1].startswith("-") else ""
            found.setdefault(arg, []).append(value)
            i += 2 if value else 1
        else:
            i += 1
    return found


def describe(cmd: list[str] | None) -> list[dict[str, Any]]:
    """Return one entry per setting in a llama-server command, labelled by effect."""
    if not cmd:
        return []
    f = _flags(cmd)
    first = lambda *names: next((f[n][0] for n in names if n in f), None)  # noqa: E731
    out: list[dict[str, Any]] = []

    def add(name: str, value: str, effect: str, note: str) -> None:
        out.append({"name": name, "value": value, "effect": effect,
                    "effect_label": EFFECT_LABELS[effect], "note": note})

    k, v = first("--cache-type-k", "-ctk") or "f16", first("--cache-type-v", "-ctv") or "f16"
    (k_label, k_eff), (v_label, v_eff) = _CACHE.get(k, (k.upper(), REDUCED)), _CACHE.get(v, (v.upper(), REDUCED))
    cache = k_label if k == v else f"K {k_label}, V {v_label}"
    reduced = REDUCED in (k_eff, v_eff)
    add("KV cache", cache, REDUCED if reduced else FULL,
        "Stores conversation memory at lower precision to save memory. Code and tool calls can change."
        if reduced else "Conversation memory is kept at full precision.")

    slots = int(first("-np", "--parallel") or 1)
    ctx = first("-c", "--ctx-size")
    if ctx:
        per = int(ctx) // max(1, slots)
        add("Context window", f"{per:,} tokens" + (f" per request ({int(ctx):,} total)" if slots > 1 else ""),
            FULL, "Longer prompts are rejected, never silently cut, unless you enable context shifting.")
    if slots > 1:
        add("Parallel requests", str(slots), VARIES,
            "Requests run side by side. Batched math can round differently, so identical "
            "temperature-0 prompts may word replies slightly differently.")
    if "--cache-reuse" in f:
        add("Prompt cache reuse", f"chunks of {f['--cache-reuse'][0]} tokens", VARIES,
            "Reuses matching parts of earlier prompts to answer sooner. Exact wording can depend on what is cached.")
    fa = first("-fa", "--flash-attn")
    if fa is not None:
        add("Flash attention", {"on": "On", "off": "Off", "auto": "Auto"}.get(fa, fa or "On"), FULL,
            "Computes the same attention in fewer memory passes.")

    ngl = first("-ngl", "--n-gpu-layers", "--gpu-layers")
    overrides = f.get("-ot", []) + f.get("--override-tensor", [])
    if "--fit" in f and first("--fit") != "off":
        place = "llama.cpp automatic fit"
    elif ngl in ("0",):
        place = "CPU only"
    elif ngl:
        place = "All layers on GPU" if int(ngl) >= 999 else f"{ngl} layers on GPU"
    else:
        place = "Engine default"
    if overrides:
        place += " · " + ("experts in RAM for some layers" if any("exps" in o for o in overrides)
                          else f"{len(overrides)} tensor placement rules")
    add("Placement", place, FULL, "Where layers and experts run changes speed and memory, not results.")
    load_mode = first("--load-mode", "-lm")
    if load_mode == "none":
        add("Model loading", "Copied into RAM", FULL,
            "Experts kept in RAM are loaded into pinned memory, so long prompts process faster. Same weights.")
    elif any("exps" in o for o in overrides):
        add("Model loading", "Read from the file as needed", FULL,
            "Experts kept in RAM are read from the model file on demand. Same weights.")
    if "--device" in f:
        add("Device", first("--device") or "", FULL, "Runs on the selected accelerator.")
    batch, ubatch = first("-b", "--batch-size"), first("-ub", "--ubatch-size")
    if batch or ubatch:
        add("Batch size", " / ".join(x for x in (batch, ubatch) if x), FULL,
            "How many prompt tokens are processed at once.")
    threads = first("-t", "--threads")
    if threads:
        add("CPU threads", threads, FULL, "Threads used for work on the CPU.")
    if "--jinja" in f:
        add("Chat template", "From the model file", FULL, "Formats messages and tools the way the model was trained.")
    if "--mmproj" in f:
        add("Vision projector", "Loaded" + (" on CPU" if "--no-mmproj-offload" in f else ""), FULL,
            "Reads images with the model's own projector file.")
    budget, mode = first("--reasoning-budget"), first("--reasoning", "-rea")
    if mode == "off" or budget == "0":
        add("Reasoning", "Off", CHANGES, "The model answers without thinking first. Harder tasks can suffer.")
    elif budget and budget.lstrip("-").isdigit() and int(budget) > 0:
        add("Reasoning", f"Limited to {int(budget):,} tokens", CHANGES,
            "Thinking stops at this limit and the model must answer. Long reasoning can be cut short.")
    else:
        add("Reasoning", "Unrestricted (model default)", FULL,
            "Models that think can reason until they finish. Vulcaris never stops them early.")
    draft, spec = first("-md", "--model-draft"), first("--spec-type")
    if draft or (spec and spec != "none"):
        add("Speculative decoding", "Draft model" if draft else "Reuse repeated text", VARIES,
            "Tokens are proposed ahead and the model checks every one, keeping only what it would have written. "
            "Checking several tokens at once can shift rounding, so long replies may differ late in the text.")
    return out


def summary(cmd: list[str] | None) -> dict[str, Any]:
    items = describe(cmd)
    reduced = [i["name"] for i in items if i["effect"] in (REDUCED, CHANGES)]
    return {
        "settings": items,
        "full_quality": not reduced,
        "reduced": reduced,
        "guarantees": GUARANTEES,
    }
