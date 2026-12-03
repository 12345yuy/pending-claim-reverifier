import sys
import unittest
from pathlib import Path

# Ensure the src package is importable when tests are run from the project root.
PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT / "src"))

from pending_claim_reverifier import (
    decide_status,
    drop_closed,
    summarize_statuses,
    is_checkable,
)


class TestPureFunctions(unittest.TestCase):
    # decide_status -----------------------------------------------------

    def test_closed_no_expect_success(self):
        self.assertEqual(decide_status(0, "anything", None), "closed")

    def test_closed_with_expect_present(self):
        self.assertEqual(decide_status(0, "found marker", "marker"), "closed")

    def test_open_with_expect_missing(self):
        self.assertEqual(decide_status(0, "nothing found here", "marker"), "open")

    def test_open_nonzero_exit(self):
        self.assertEqual(decide_status(1, "error output", None), "open")

    def test_unknown_when_no_exit(self):
        self.assertEqual(decide_status(None, "", None), "unknown")

    # drop_closed -------------------------------------------------------

    def test_drop_closed_filters_correctly(self):
        claims = [
            {"id": 1, "title": "A"},
            {"id": 2, "title": "B"},
            {"id": 3, "title": "C"},
        ]
        statuses = ["closed", "open", "unknown"]
        kept = drop_closed(claims, statuses)
        self.assertEqual(len(kept), 2)
        self.assertListEqual([c["id"] for c in kept], [2, 3])

    # summarize_statuses ------------------------------------------------

    def test_summarize_counts(self):
        statuses = ["open", "closed", "open", "unknown", "closed"]
        summary = summarize_statuses(statuses)
        expected = {"open": 2, "closed": 2, "unknown": 1, "total": 5}
        self.assertDictEqual(summary, expected)

    # is_checkable -------------------------------------------------------

    def test_is_checkable_true(self):
        claim = {"id": 1, "check": "echo hi"}
        self.assertTrue(is_checkable(claim))

    def test_is_checkable_missing(self):
        claim = {"id": 2}
        self.assertFalse(is_checkable(claim))

    def test_is_checkable_empty_string(self):
        claim = {"id": 3, "check": "   "}
        self.assertFalse(is_checkable(claim))


if __name__ == "__main__":
    unittest.main()
