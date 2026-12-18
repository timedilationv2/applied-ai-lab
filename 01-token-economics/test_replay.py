import unittest
from replay import events, retain, replay, DEPTHS


class TestReplay(unittest.TestCase):
    def test_balanced_delay_positions(self):
        for depth in DEPTHS:
            positions = [next(i for i, e in enumerate(events(c, depth))
                              if e["status"] == "delayed") for c in range(64)]
            self.assertEqual(sorted(positions), list(range(depth)) * 1 if depth == 64
                             else sorted(list(range(depth)) * (64 // depth)))

    def test_old_exception(self):
        self.assertEqual(replay(0, 8, "last4")["evidence"], 0)
        self.assertEqual(replay(0, 8, "ledger")["evidence"], 1)

    def test_current_delay_counts_once(self):
        rows = retain(list(events(4, 8)), "ledger")
        self.assertEqual(len(rows), 4)
        self.assertEqual(replay(4, 8, "last4")["evidence"], 1)

    def test_ledger_cannot_answer_hub_question(self):
        self.assertNotIn("hub", retain(list(events(0, 8)), "ledger")[0])

    def test_total_includes_earlier_calls(self):
        row = replay(0, 8, "full")
        self.assertGreater(row["input_tokens"], row["final_tokens"])

    def test_out_of_order_scans_break_equivalence(self):
        rows = list(events(0, 8))
        rows[-1], rows[0] = rows[0], rows[-1]
        self.assertNotEqual(retain(rows, "latest"), retain(rows, "last4"))
