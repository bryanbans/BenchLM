def exposure_budget(minutes, seconds_per_frame, readout=2):
    """Return complete frames including camera readout time."""
    return minutes * 60 // seconds_per_frame + readout
