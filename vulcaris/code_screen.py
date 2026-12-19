"""Opt-in Windows grading for paired placement checks."""
import os
import re

from vulcaris import sandbox

LIMIT = 192
TASKS = (
    ("Signal peaks", "Return indices of interior values strictly greater than both neighbors.",
     [([], []), ([3, 3, 1], []), ([1, 4, 0, 2, -1], [1, 3])]),
    ("Counter resets", "Return the sum of positive increases between consecutive readings. Ignore drops.",
     [([], 0), ([7], 0), ([4, 9, 1, 1, 3], 7)]),
    ("Packet runs", "Return a list of (value, count) tuples for consecutive runs, in order.",
     [([], []), ([0], [(0, 1)]), ([2, 2, 1, 2], [(2, 2), (1, 1), (2, 1)])]),
    ("Missing IDs", "Return a sorted list of missing integers between the minimum and maximum. Empty input returns [].",
     [([], []), ([3, 3], []), ([4, -1, 1, 1], [0, 2, 3])]),
    ("Rolling sums", "Return a list of sums of every consecutive window of three values, stride one.",
     [([], []), ([1, 2], []), ([4, -2, 1, 5], [3, 4])]),
)


def require_isolation():
    if os.name != "nt":
        raise ValueError("Executable screening requires Windows AppContainer.")
    status = sandbox.verify_isolation_boundary()
    if not (status.mechanism == "windows-appcontainer-job" and status.available and status.verified
            and status.network_blocked and status.user_files_blocked):
        raise ValueError("Isolation verification failed. Run sandbox-check.")


LEGACY_STUDY = "native-executable-v1"
STUDY = "native-executable-v2"
# Change operands, retaining the operation and original instruction.
EXAMPLES = (
    ("a = [4, 7]; b = a; b.append(9); print(len(a))", "3"),
    ("print(sorted(['K', 'Orbit', 'Q'], key=len)[1])", "Q"),
    ("print('Sunrise'[-3:])", "ise"),
    ("print('mom'.replace('m', 'p', 1))", "pom"),
    ("def f(x, n=3):\n    return x * n\nprint(f('Go', 2))", "GoGo"),
)
# One fixed contrast per pair. Default argument is a previously passing control.
CONTRASTS = (
    ("Shared list", "a=[1]; b=a; b.append(2); print(len(a))"),
    ("Stable sort", "print(sorted(['Z','Alpha','B'],key=len)[1])"),
    ("Negative index", "print('BenchLM'[ -3: ])"),
    ("Replace once", "print('aba'.replace('a','x',1))"),
    ("Default argument", "def f(x,n=3):\n    return x*n\nprint(f('Ab',2))"),
)


def study_checks(pairs, *, legacy=False):
    """Hold the target fixed. Change either the instruction or code spacing."""
    result = []
    for pair, (name, spaced), (example, target) in zip(with_functions(pairs), CONTRASTS, EXAMPLES, strict=True):
        prompt, answer = dict(pair)[name]
        if name == "Replace once":
            code = prompt.removeprefix("Python 3: ").removesuffix(". Return only the printed output.")
        else:
            code = prompt.split("\n", 1)[1]
        if "".join(code.split()) != "".join(spaced.split()) or code == spaced:
            raise ValueError("Spacing contrast changed the program.")
        wording = prompt.replace("Return only the printed output.", "Reply with exactly what appears on stdout.")
        result.append((*pair, (name + " / wording", (wording, answer)),
                       (name + " / spacing", (prompt.replace(code, spaced), answer))))
        if not legacy:
            result[-1] += ((name + " / equivalent", (prompt.replace(code, example), target)),)
    return result


def fixtures(pairs):
    require_isolation()
    return with_functions(pairs)


def with_functions(pairs):
    result = []
    for pair, (label, instruction, cases) in zip(pairs, TASKS, strict=True):
        prompt = ("Write Python 3 code defining solve(values) for a list of integers. " + instruction
                  + " Return only raw Python code without Markdown or explanation.")
        result.append((*pair, (label, (prompt, cases))))
    return result


def grade(response, cases, finish):
    require_isolation()
    code = response.strip()
    fence = re.fullmatch(r"```(?:python|py)?[ \t]*\n(.*?)\n```", code, re.I | re.S)
    completed = bool(code) and finish == "stop"
    result = dict(completed=completed, format_ok=None, semantic_ok=None, result="incomplete")
    if not completed:
        return result
    result["format_ok"] = "```" not in code
    if fence:
        code = fence.group(1)
    harness = """import unittest
class TestSolution(unittest.TestCase):
    def test_behavior(self):
        from solution import solve
        for values, expected in %r:
            self.assertEqual(solve(values), expected)
""" % cases
    run = sandbox.run_isolated_grading({"solution.py": code}, harness, timeout_s=5)
    verdict = run.verdict or {}
    if run.timed_out:
        result["result"] = "timeout"
    elif "test_behavior" not in (verdict.get("checks") or {}):
        result["result"] = "unverified"
    else:
        ok = (run.returncode == 0 and verdict.get("passed") is True
              and verdict["checks"]["test_behavior"] is True)
        result.update(semantic_ok=ok, result="behavior" if not ok else "pass" if result["format_ok"] else "format")
    return result
