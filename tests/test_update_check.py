import unittest

from vulcaris import update_check as uc


def run(**kw):
    base = dict(machine="m1", model_id="qwen2.5-coder-7b", sha256="s", context_length=2048, kv_quant="f16",
                preset=None, reserve_gib=0, tuning_task=None, duration_s=0, app="0.35.0", build="b13171",
                decode_tok_s=150.0, first_token_ms=120, load_s=3.0, chat_checks_passed=2, gpu_layers=28,
                placement="benchlm", threads=8, planned_backend="cuda", recorded=1)
    base.update(kw)
    return base


class UpdateCheckTests(unittest.TestCase):
    def test_baseline_is_same_setup_on_another_version(self):
        old = run(id=1, app="0.34.0", decode_tok_s=149.0)
        other_model = run(id=2, app="0.34.0", model_id="qwen3-30b-a3b")
        other_ctx = run(id=3, app="0.34.0", context_length=4096)
        same_version = run(id=4)
        now = run(id=5)
        runs = [now, same_version, other_ctx, other_model, old]
        self.assertEqual(uc.baseline_for(runs, now)["id"], 1)
        self.assertIsNone(uc.baseline_for([now, same_version], now))
        engine_only = run(id=6, build="b13041")
        self.assertEqual(uc.baseline_for([now, engine_only], now)["id"], 6)

    def test_other_machine_never_counts(self):
        self.assertIsNone(uc.baseline_for([run(id=2, machine="m2", app="0.34.0")], run(id=1)))

    def test_verdicts_and_thresholds(self):
        before = run(app="0.34.0")
        self.assertEqual(uc.compare(run(decode_tok_s=146.0), before)["verdict"], "same")
        self.assertIn("within 1%", uc.compare(run(decode_tok_s=149.9), before)["summary"])
        slow = uc.compare(run(decode_tok_s=120.0), before)
        self.assertEqual(slow["verdict"], "slower")
        self.assertIn("20% slower", slow["summary"])
        self.assertIn("previous version", slow["summary"])
        self.assertEqual(uc.compare(run(decode_tok_s=170.0), before)["verdict"], "faster")
        # A long first-token wait counts only when it is also a real delay.
        self.assertEqual(uc.compare(run(first_token_ms=160), before)["verdict"], "same")
        self.assertEqual(uc.compare(run(first_token_ms=400), before)["verdict"], "slower")
        self.assertEqual(uc.compare(run(load_s=4.0), before)["verdict"], "same")
        self.assertEqual(uc.compare(run(load_s=7.0), before)["verdict"], "slower")
        self.assertEqual(uc.compare(run(chat_checks_passed=1), before)["verdict"], "slower")

    def test_planner_changes_are_shown_not_required(self):
        result = uc.compare(run(gpu_layers=20, placement="llama_cpp_fit"), run(app="0.34.0"))
        self.assertEqual(result["planned_changes"]["gpu_layers"], {"before": 28, "now": 20})
        self.assertIn("placement", result["planned_changes"])
        self.assertNotIn("threads", result["planned_changes"])

    def test_pending_lists_each_setup_once_by_its_newest_run(self):
        runs = [run(id=3, app="0.34.0", model_id="a"), run(id=2, app="0.33.0", model_id="a"),
                run(id=1, app="0.35.0", model_id="b"), run(id=0, app="0.34.0", model_id="b")]
        pending = uc.pending(runs, "0.35.0", "b13171", "m1")
        self.assertEqual([p["model_id"] for p in pending], ["a"])
        self.assertEqual(pending[0]["app"], "0.34.0")
        self.assertEqual(uc.pending(runs, "0.35.0", "b13171", "other"), [])


if __name__ == "__main__":
    unittest.main()
