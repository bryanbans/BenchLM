"""User-selected cache precision presets for local inference."""

RUNTIME_PROFILES = {
    "quality": "f16",
    "balanced": "q8_0",
    "max_speed": "q4_0",
}
DEFAULT_RUNTIME_PROFILE = "quality"


def profile_for_cache(kv_quant: str) -> str:
    return next((name for name, value in RUNTIME_PROFILES.items() if value == kv_quant), DEFAULT_RUNTIME_PROFILE)
