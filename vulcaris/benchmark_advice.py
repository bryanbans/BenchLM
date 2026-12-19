"""Local interpretation of short benchmark runs. Never part of a public report."""


def explain_run(report, hardware, previous=None):
    """Prioritize observed limits. Thresholds are prompts for follow-up tests."""
    findings = []

    def add(title, evidence, next_step, route=None):
        findings.append(dict(title=title, evidence=evidence, next_step=next_step, route=route))

    ram = report.get("peak_system_ram_gib")
    total = hardware.ram_total_gb
    shared = any(g.shared_memory for g in hardware.gpus)
    if ram is not None and total > 0 and ram >= total * .90:
        add("Little system memory left",
            f"All apps together used {ram:.1f} of {total:.1f} GiB at the sampled peak."
            + (" Your graphics also share system memory." if shared else ""),
            "Close memory-heavy apps and repeat the test. If usage stays high, try a smaller model.",
            "models")

    vram = report.get("peak_system_vram_gib")
    if (vram is not None and report.get("planned_backend") == "cuda" and not shared
            and len(hardware.gpus) == 1 and hardware.gpus[0].backend == "cuda"):
        capacity = hardware.gpus[0].vram_total_gb
        if capacity > 0 and vram >= capacity * .95:
            add("Graphics memory is nearly full",
                f"System-wide use peaked at {vram:.2f} of {capacity:.2f} GiB on the GPU.",
                "Close GPU-heavy apps. Compare a shorter context or a smaller model to leave room for the desktop.",
                "tune")

    checks = report.get("checks", {})
    missed = [name.lower() for name, passed in checks.items() if not passed]
    if missed:
        lost = previous and any(previous.get("checks", {}).get(name) and not ok for name, ok in checks.items())
        add("A previously passing check failed" if lost else "Check answer quality",
            "Missed the exact answer for " + " and ".join(missed) + ". Extra wording can also fail a check.",
            "Repeat with the earlier settings before switching." if lost else
            "Try a question with a known answer in Chat before relying on this model. Speed alone cannot predict accuracy.")

    first = report.get("first_three_tok_s")
    last = report.get("last_three_tok_s")
    phases = report.get("phases")
    if phases:
        early, late = phases[0], phases[-1]
        first, last = early["decode_tok_s"], late["decode_tok_s"]
        if min(early["replies"], late["replies"]) < 3:
            add("Few replies in the comparison windows",
                "At least one end of this test had fewer than three replies.",
                "Use a longer test or smaller model before judging a speed change.")
            first = None
        elif late["first_token_ms"] - early["first_token_ms"] >= max(100, .25 * early["first_token_ms"]):
            add("Later replies took longer to start",
                f"Median first-token delay rose from {early['first_token_ms']:g} to {late['first_token_ms']:g} ms.",
                "Repeat with background work paused and check whether the delay returns.")
        for name, field in (("RAM", "system_ram_gib"), ("VRAM", "system_vram_gib")):
            a, b = early[field], late[field]
            if a is not None and b is not None and b - a >= .5:
                add(f"System {name} use rose",
                    f"Median usage increased by {b-a:.2f} GiB from the first to the last third.",
                    "Repeat with other apps closed. System-wide readings cannot identify a model memory leak.")
    if first and last is not None and last <= .8 * first:
        add("Later replies slowed down",
            f"The median fell from {first:g} to {last:g} tok/s from early to late replies.",
            "Repeat on the same power setting with background work paused. Timing alone cannot establish thermal throttling.")

    speed = report.get("decode_tok_s")
    if speed and previous and previous.get("decode_tok_s") and speed <= .90 * previous["decode_tok_s"]:
        reference = "baseline" if report.get("preset") else "previous run"
        add("Generation was slower",
            f"Median speed fell from {previous['decode_tok_s']:g} to {speed:g} tok/s against the {reference}.",
            "Repeat under similar load. If the difference holds, favor the faster settings for short replies.", "tune")
    if report.get("first_token_ms", 0) >= 1000:
        add("Replies take time to start",
            f"The first token took {report['first_token_ms'] / 1000:.1f} seconds on a short prompt after loading.",
            "Try a smaller model and compare first-token time separately from generation speed.", "models")
    if speed and speed < 5:
        add("Long replies may feel slow",
            f"At {speed:g} tok/s, another 100 tokens would take about {100 / speed:.0f} seconds at this rate.",
            "Ask for concise replies or compare the Fastest preset for this model.", "tune")
    placement = report.get("placement")
    if report.get("planned_backend") == "cpu" and hardware.gpu_backend != "cpu":
        add("The installed engine uses the CPU",
            "Vulcaris detected graphics hardware but the runtime selected CPU mode.",
            "Review engine options in Setup. If a compatible GPU build is available, compare it with CPU mode.",
            "setup")
    elif placement == "cpu_ram":
        add("Generation runs on the CPU",
            f"The plan uses {report['threads']} CPU threads and keeps the model in system memory.",
            "Compare thread counts in Optimize My PC. If replies still feel slow, try fewer model parameters.",
            "tune")
    elif placement == "hybrid_gpu_ram" and not shared:
        add("Work is split between CPU and GPU",
            f"The plan assigns {report['gpu_layers']} layers to graphics and keeps some weights in system RAM.",
            "Compare a smaller model that fits entirely on the GPU. CPU work can limit each generated token.",
            "models")
    elif shared:
        add("Graphics share system memory",
            "The GPU draws from the same memory pool as your apps.",
            "Leave room for the desktop. Try a smaller context before increasing model size.", "tune")

    if not findings and speed:
        add("No clear bottleneck in this test",
            f"Median generation was {speed:g} tok/s. Both exact-answer checks passed."
            if len(checks) == 2 else f"Median generation was {speed:g} tok/s.",
            "Try a typical prompt for your workload. Longer inputs can change response times and memory use.")
    return findings
