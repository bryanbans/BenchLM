"""Replay the Night Signals festival case on a real local vision model."""

from __future__ import annotations

import base64
import json
import re
import time
from io import BytesIO
from pathlib import Path
from uuid import uuid4

from PIL import Image, ImageDraw, ImageFont

from vulcaris.calibrate import ResourceSampler
from vulcaris.cases import digest, installation_id
from vulcaris.documents import extract_document
from vulcaris.profiles import now_utc_iso
from vulcaris.storage import evals_dir

CASE = "night-signals-v1"
REPLY_LIMIT = 4096
TIMES = {"saturday": ("18:10", "18:40", True), "matinee": ("18:35", "18:25", False)}
QUESTION = (
    "Can I see Tide Lines and Glass Birds on Saturday? Give the original and revised "
    "Glass Birds times, the room if known, and explain the walk. Cite each source "
    "as [Source: filename, p. X] or [Source: filename] for images."
)
FIELDS = (
    "board_time",
    "revised_time",
    "both_possible",
    "room",
    "board_source",
    "change_source",
    "walk_source",
)


def festival_case(variant="saturday"):
    if variant not in TIMES:
        raise ValueError("Unknown festival case variant.")
    original, revised, _ = TIMES[variant]
    image = Image.new("RGB", (720, 294), "#142e31")
    draw = ImageDraw.Draw(image)
    for y, label, size, color in [
        (22, "GLASSHOUSE  /  LOBBY BOARD", 23, "#a5e7ce"),
        (87, "Glass Birds", 46, "white"),
        (165, "Start   " + original, 36, "white"),
        (226, "Screen", 27, "white"),
    ]:
        draw.text((34, y), label, font=ImageFont.load_default(size=size), fill=color)
    draw.rectangle((146, 226, 239, 260), fill="#b0a89b")
    output = BytesIO()
    image.save(output, format="PNG")
    programme = (
        Path(__file__).with_name("fixtures").joinpath("Programme.pdf").read_bytes()
    )
    sources = [
        extract_document("Programme.pdf", programme),
        extract_document(
            "Update.txt",
            f"Saturday duty manager: Glass Birds will now start at {revised}. This overrides the lobby board. Screen assignment pending.".encode(),
        ),
        {
            "name": "Board.png",
            "kind": "image",
            "content": "data:image/png;base64,"
            + base64.b64encode(output.getvalue()).decode(),
        },
    ]
    sources[-1]["region"] = {"label": original}
    sources[0]["pdf"] = base64.b64encode(programme).decode()
    return {"case": CASE, "variant": variant, "prompt": QUESTION, "sources": sources}


def score_answer(answer, variant):
    return score_fields(answer, festival_expected(variant))


def festival_expected(variant):
    original, revised, possible = TIMES[variant]
    return dict(
        zip(
            FIELDS,
            (
                original,
                revised,
                possible,
                "unconfirmed",
                "Board.png",
                "Update.txt, p. 1",
                "Programme.pdf, p. 2",
            ),
        )
    )


def parse_answer(answer):
    """The JSON object a case answer contains, or None when it is not one."""
    try:
        parsed = json.loads(re.sub(r"^\s*```(?:json)?\s*|\s*```\s*$", "", answer or ""))
    except ValueError:
        return None
    return parsed if isinstance(parsed, dict) else None


def same_value(received, expected, loose=False):
    if loose and isinstance(received, str) and isinstance(expected, str):
        return " ".join(received.split()).casefold() == " ".join(expected.split()).casefold()
    return type(received) is type(expected) and received == expected


def score_fields(answer, expected, loose=False):
    parsed = parse_answer(answer) or {}
    return {key: key in parsed and same_value(parsed[key], value, loose) for key, value in expected.items()}


def run_vision_eval(
    engine,
    model_id="qwen2.5-vl-7b",
    variant="saturday",
    evals_root=None,
    personal_case=None,
    reserve_gb=0,
    context_length=None,
    kv_quant=None,
    case_id=None,
    loose=False,
    checker=None,
    extra=None,
):
    start = time.perf_counter()
    case = personal_case if personal_case is not None else festival_case(variant)
    has_image = any(s["kind"] == "image" for s in case["sources"])
    settings = {
        "context_length": int(context_length or engine.config.default_context),
        "kv_quant": kv_quant or engine.config.kv_quant,
        "reserve_gb": float(reserve_gb),
    }
    if (
        settings["kv_quant"] not in ("q8_0", "f16", "q4_0")
        or not 256 <= settings["context_length"] <= 262144
        or not 0 <= settings["reserve_gb"] <= 1024
    ):
        raise ValueError("Invalid runtime settings.")
    case_id = case_id or (digest(case) if personal_case is not None else CASE + "/" + variant)
    model = engine.resolve_model(model_id)

    def elapsed():
        return round((time.perf_counter() - start) * 1000, 1)

    report = {
        "task": "personal-case" if personal_case is not None else CASE,
        "case_id": case_id,
        "case_revision": digest({k: case.get(k) for k in ("prompt", "checks", "sources", "assertions", "files")})[:12],
        "installation": installation_id(),
        "settings": settings,
        "schema_version": "1.0",
        "variant": variant,
        "model_id": model.id,
        "model_name": model.name,
        "recorded_at_utc": now_utc_iso(),
        "passed": False,
        "backend_mode": "unavailable",
        "ttft_ms": None,
        "setup_ms": None,
        "checks": {},
        "hardware": {
            "gpu": engine.hardware.gpu_name,
            "vram_gb": engine.hardware.gpu_vram_gb,
        },
        **(extra or {}),
    }
    sampler = ResourceSampler()
    try:
        if has_image and "vision" not in model.capabilities:
            raise ValueError("Choose a vision model with a downloaded projector.")
        # Exclude the outgoing model from this setup's sampled memory peak.
        engine.stop()
        sampler.start()
        st = engine.launch(model.id, **settings)
        while st["lifecycle"] == "loading" and elapsed() < 120000:
            time.sleep(0.2)
            st = engine.status()
        report.update(
            setup_ms=elapsed(),
            backend_mode=st["backend_mode"],
            plan=st.get("active_plan"),
        )
        if (
            st["lifecycle"] != "ready"
            or st["backend_mode"] != "llama-server"
            or (has_image and not st.get("mmproj_path"))
        ):
            raise ValueError(
                st.get("last_error")
                or "Install llama-server, the vision weights, and their matching projector."
            )
        process = engine.state.process

        def file_stamp(value):
            if not value:
                return None
            path = Path(value)
            stat = path.stat()
            return [path.name, stat.st_size, stat.st_mtime_ns]

        plan = report["plan"]
        report["setup_key"] = digest(
            [
                model.id,
                settings,
                report["hardware"],
                plan["gpu_layers"],
                plan["moe_offload_pattern"],
                file_stamp(st["gguf_path"]),
                file_stamp(st.get("mmproj_path")),
                file_stamp(engine.hardware.llama_server_path),
            ]
        )
        fields = list(case["checks"]) if personal_case is not None else FIELDS
        text = (
            case["prompt"]
            + "\nReturn only a JSON object with these keys: "
            + json.dumps(fields)
        )
        text += (
            ". Return every value as a string. Use the supplied evidence."
            if personal_case is not None
            else ". Times in HH:MM, both_possible a boolean, room 'unconfirmed' if unknown. "
            "Source fields contain only filename for the board, or filename, p. X for text."
        )
        parts = [{"type": "text", "text": text}]
        for source in case["sources"]:
            if source["kind"] == "document":
                for page, content in enumerate(source["pages"], 1):
                    parts.append(
                        {
                            "type": "text",
                            "text": f"\n[Source: {source['name']}, p. {page}]\n{content}",
                        }
                    )
            else:
                parts.extend(
                    [
                        {"type": "text", "text": "\nImage: " + source["name"]},
                        {"type": "image_url", "image_url": {"url": source["content"]}},
                    ]
                )
        content = parts if has_image else "\n".join(p["text"] for p in parts)
        pieces = []
        thought = 0
        finish = None
        inference = time.perf_counter()
        for raw in engine.stream_chat_completions(
            {
                "model": model.id,
                "messages": [{"role": "user", "content": content}],
                "temperature": 0,
                "seed": 42,
                # Reasoning models think before answering. Leave room so a cut-off is rare, and record it.
                "max_tokens": REPLY_LIMIT,
            }
        ):
            line = raw.decode().strip()
            if line.startswith("data:") and line[5:].strip() != "[DONE]":
                packet = json.loads(line[5:])
                if packet.get("error"):
                    raise ValueError(str(packet["error"]))
                rate = (packet.get("timings") or {}).get("predicted_per_second")
                if isinstance(rate, (int, float)) and rate > 0:
                    report["decode_tok_s"] = round(rate, 1)
                for choice in packet.get("choices", []):
                    finish = choice.get("finish_reason") or finish
                    thought += len(choice.get("delta", {}).get("reasoning_content") or "")
                    piece = choice.get("delta", {}).get("content")
                    if piece:
                        if not pieces:
                            report["ttft_ms"] = round(
                                (time.perf_counter() - inference) * 1000, 1
                            )
                        pieces.append(piece)
        report["answer"] = "".join(pieces)
        report["reply_limit"] = REPLY_LIMIT
        report["finish_reason"] = finish
        report["reasoning_chars"] = thought
        if finish == "length":
            report["truncated"] = True
            raise ValueError(f"The reply reached the {REPLY_LIMIT}-token limit before it finished"
                             + (", while the model was still reasoning" if thought and not report["answer"].strip() else "")
                             + ". This run was not scored.")
        if process is not engine.state.process:
            raise ValueError(
                "The active engine changed during the run. Replay this case."
            )
        report["checks"] = (
            checker(report["answer"]) if checker is not None
            else score_fields(report["answer"], case["checks"], loose)
            if personal_case is not None
            else score_answer(report["answer"], variant)
        )
        report["passed"] = all(report["checks"].values())
        if not report["passed"]:
            report["error"] = (
                "Inspect the saved answer and failed checks before trying another model."
            )
    except Exception as exc:
        report["error"] = str(exc)
    finally:
        report["total_elapsed_ms"] = elapsed()
        sampler.stop()
        report["peak_vram_gb"] = sampler.peak_vram_gb
        report["reserve_met"] = (
            None
            if sampler.peak_vram_gb is None
            else engine.hardware.gpu_vram_gb - sampler.peak_vram_gb
            >= settings["reserve_gb"]
        )
    root = Path(evals_root or evals_dir())
    root.mkdir(parents=True, exist_ok=True)
    path = root / f"vision_{uuid4().hex}.json"
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(report, indent=2), encoding="utf-8")
    tmp.replace(path)
    return report, path
