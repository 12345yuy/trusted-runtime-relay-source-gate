import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.core import evaluate, is_blocked, is_success


class HelperTests(unittest.TestCase):
    def test_success_200(self):
        self.assertTrue(is_success(200))

    def test_success_299(self):
        self.assertTrue(is_success(299))

    def test_success_rejects_199(self):
        self.assertFalse(is_success(199))

    def test_success_rejects_300(self):
        self.assertFalse(is_success(300))

    def test_success_rejects_none(self):
        self.assertFalse(is_success(None))

    def test_success_rejects_boolean(self):
        self.assertFalse(is_success(True))

    def test_blocked_401(self):
        self.assertTrue(is_blocked(401))

    def test_blocked_403(self):
        self.assertTrue(is_blocked(403))

    def test_blocked_rejects_500(self):
        self.assertFalse(is_blocked(500))

    def test_blocked_rejects_boolean(self):
        self.assertFalse(is_blocked(False))


class EvaluateTests(unittest.TestCase):
    def test_invalid_status(self):
        result = evaluate({"direct_probe_status": 99})
        self.assertEqual(result["verdict"], "invalid_observation")
        self.assertEqual(result["exit_code"], 2)
        self.assertEqual(result["next_step"], "fix_observation")

    def test_boolean_status_is_invalid(self):
        self.assertEqual(
            evaluate({"direct_probe_status": True})["verdict"],
            "invalid_observation",
        )

    def test_direct_allowed(self):
        result = evaluate({"direct_probe_status": 204})
        self.assertEqual(result["verdict"], "direct_allowed")
        self.assertEqual(result["exit_code"], 0)
        self.assertEqual(result["next_step"], "call_directly_no_relay_needed")

    def test_relay_required_and_working(self):
        result = evaluate({
            "direct_probe_status": 403,
            "relay_probe_status": 200,
            "gift_quota_deducted_on_relay": True,
        })
        self.assertEqual(result["verdict"], "relay_required_working")
        self.assertEqual(result["exit_code"], 0)
        self.assertEqual(result["next_step"], "keep_relay_path")

    def test_relay_success_without_deduction(self):
        result = evaluate({
            "direct_probe_status": 401,
            "relay_probe_status": 200,
            "gift_quota_deducted_on_relay": False,
        })
        self.assertEqual(result["verdict"], "relay_works_no_gift_deduction")
        self.assertEqual(result["exit_code"], 1)
        self.assertEqual(result["next_step"], "check_quota_source_before_burning")

    def test_relay_success_with_unverified_deduction(self):
        result = evaluate({
            "direct_probe_status": 403,
            "relay_probe_status": 201,
            "gift_quota_deducted_on_relay": None,
        })
        self.assertEqual(result["verdict"], "relay_works_deduction_unverified")
        self.assertEqual(result["exit_code"], 1)
        self.assertEqual(result["next_step"], "verify_deduction_with_one_probe")

    def test_blocked_direct_and_untested_relay(self):
        result = evaluate({"direct_probe_status": 403})
        self.assertEqual(result["verdict"], "direct_blocked_relay_untested")
        self.assertEqual(result["exit_code"], 1)
        self.assertEqual(result["next_step"], "probe_trusted_runtime_relay")

    def test_both_paths_blocked(self):
        result = evaluate({
            "direct_probe_status": 401,
            "relay_probe_status": 403,
        })
        self.assertEqual(result["verdict"], "relay_also_blocked")
        self.assertEqual(result["exit_code"], 2)
        self.assertEqual(result["next_step"], "stop_retrying_check_governance_rules")

    def test_relay_only_evidence(self):
        result = evaluate({"relay_probe_status": 200})
        self.assertEqual(result["verdict"], "relay_only_evidence")
        self.assertEqual(result["exit_code"], 1)
        self.assertEqual(result["next_step"], "probe_direct_once_to_confirm_governance")

    def test_other_observations_are_inconclusive(self):
        result = evaluate({
            "direct_probe_status": 503,
            "relay_probe_status": 200,
        })
        self.assertEqual(result["verdict"], "inconclusive_transient")
        self.assertEqual(result["exit_code"], 1)
        self.assertEqual(result["next_step"], "retry_probe_later_do_not_conclude")

    def test_reasons_is_a_list_of_strings(self):
        result = evaluate({"direct_probe_status": 204})
        self.assertIsInstance(result["reasons"], list)
        self.assertTrue(all(isinstance(reason, str) for reason in result["reasons"]))

    def test_non_object_observation_is_invalid(self):
        result = evaluate([])
        self.assertEqual(result["verdict"], "invalid_observation")
        self.assertEqual(result["exit_code"], 2)


if __name__ == "__main__":
    unittest.main()
