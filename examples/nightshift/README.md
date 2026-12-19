# Nightshift · Meteor watch

Plan a ten-minute photo session. Each complete frame includes the exposure and two seconds of camera readout, including the last frame. The same calculation makes a useful test for a code review.

## Try the preview

Open a local copy of [index.html](index.html) in a browser. No install or network connection is needed. Move the slider with the mouse or arrow keys.

| Exposure | Time per frame | Complete frames in 600 seconds |
| ---: | ---: | ---: |
| 10 s | 12 s | 50 |
| 30 s | 32 s | 18 |
| 60 s | 62 s | 9 |
| 90 s | 92 s | 6 |

## Recreate the Studio demo

Start a local coding model in Vulcaris and open Chat. The recording used Qwen 2.5 Coder 7B with the Quality profile. Paste this prompt followed by the full contents of [starter.html](starter.html) in the same message.

> Finish this Nightshift camera planner. Replace only the TODO with JavaScript that sets count and value using textContent. Show the number of complete frames, Math.floor(600 / (Number(slider.value) + 2)), and show the selected exposure with " s" in value. Keep all styles, SVG and markup. Return the entire file in a single html code block, no explanation.

Choose **Preview** on the returned HTML and compare the slider with the table. The starter supplies the illustration, styling and event listener. The prompt supplies the math. The [recorded response](index.html) replaces the TODO with four lines of JavaScript.

## Review the Python version

Use [observatory.py](observatory.py) as a deliberately broken starter. In Projects, open a scratch thread and paste the function. To review your own tracked edit in a Git folder instead, use **Power → Git diff → Insert excerpt**.

> We have 10 minutes. Each frame takes a 60-second exposure plus 2 seconds of readout. Review this function, give the corrected return line and explain how many complete frames fit.

The starter adds readout to a frame count. Readout belongs in the duration of each frame. Run this corrected version with Python to check the answer.

```python
def exposure_budget(minutes, seconds_per_frame, readout=2):
    return minutes * 60 // (seconds_per_frame + readout)

assert exposure_budget(10, 60, 2) == 9
assert exposure_budget(1, 60, 2) == 0
assert exposure_budget(1, 58, 2) == 1
```

The last two checks distinguish a frame that needs 62 seconds from one that fits exactly in a minute.

## Benchmark a fix

On a build with isolated Python execution, open **Power → Hardware & benchmarks → Case library → New coding case**. Add [observatory.py](observatory.py) as editable. Give the model only the task below.

> Fix exposure_budget so it counts complete frames in the available minutes. Every frame includes its own readout time. Preserve the function signature.

Paste the three assertions above into the checks field, one per line. **Test starter code against checks** should fail all three. Save the case and compare one or two installed models. Check the returned patch and the test outcomes before comparing elapsed time.

[Back to Vulcaris](../../README.md) · [Projects guide](../../docs/PROJECTS.md)
