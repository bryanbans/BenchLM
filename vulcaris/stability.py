"""Time-bounded, repeated local inference with system-wide memory sampling."""
import math
import time
from statistics import median


def duration_seconds(value):
    if type(value) is not int or value not in (0, 60, 300):
        raise ValueError("Choose quick, one minute or five minutes.")
    return value


def _median(values):
    valid = [x for x in values if x is not None]
    return round(median(valid), 2) if valid else None


def sustained(turn, prompt, seconds, sampler, on_step, clock=time.monotonic):
    """Finish the in-flight reply, then stop. Assign replies by request start."""
    start = clock()
    if on_step:
        on_step(0, "Timing repeated replies")
    samples = []
    windows = [[], [], []]
    while True:
        elapsed = clock() - start
        if elapsed >= seconds:
            break
        try:
            answer, first, speed, _, _ = turn(prompt, 80)
        except InterruptedError:
            raise
        except (OSError, RuntimeError, ValueError) as exc:
            raise ValueError(f"Generation stopped after {len(samples)} replies. No stability result saved. {exc}") from exc
        if not answer.strip() or not all(x and math.isfinite(x) and x > 0 for x in (speed, first)):
            raise ValueError(f"Unusable reply after {len(samples)} timed replies. No stability result saved.")
        samples.append((first, speed))
        windows[int(3 * elapsed / seconds)].append((first, speed))
        if on_step:
            on_step(len(samples), f"Reply {len(samples)} completed at {speed:.1f} tok/s")
    end = clock()
    memory = list(sampler.timeline)
    phases = []
    for index, group in enumerate(windows):
        lo = start + seconds * index / 3
        hi = start + seconds * (index + 1) / 3
        readings = [(ram, vram) for stamp, ram, vram in memory if lo <= stamp < hi]
        phases.append(dict(replies=len(group), decode_tok_s=_median(x[1] for x in group),
                           first_token_ms=_median(x[0] for x in group),
                           system_ram_gib=_median(x[0] for x in readings),
                           system_vram_gib=_median(x[1] for x in readings)))
    if not samples:
        raise ValueError("No timed replies. Repeat the test with the PC awake.")
    return samples, dict(duration_s=seconds, elapsed_s=round(end-start, 2),
                         replies=len(samples), phases=phases)
