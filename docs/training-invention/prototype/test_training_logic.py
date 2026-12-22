import unittest
from training_logic import score_attempt, mastery, Ladder, rank_scenarios, queue_routine

GHOST = [(float(i), float(-i)) for i in range(30)]


class TestSpray(unittest.TestCase):
    def test_perfect_attempt_scores_high(self):
        r = score_attempt(GHOST, GHOST, GHOST, GHOST)
        self.assertEqual(r["shots"], 30)
        self.assertGreater(r["score"], 40)  # grouping of a line is wide
        self.assertIn("21-30", r["phases"])

    def test_tight_grouping_beats_scatter(self):
        tight = [(0.1 * (i % 3), 0.1 * (i % 2)) for i in range(30)]
        scatter = [(float((i * 7) % 20), float((i * 11) % 20)) for i in range(30)]
        self.assertGreater(score_attempt(tight, GHOST, tight, tight)["score"],
                           score_attempt(scatter, GHOST, scatter, scatter)["score"])

    def test_moving_first_shot_penalized(self):
        still = score_attempt(GHOST, GHOST, GHOST, GHOST, 0.0)["score"]
        moving = score_attempt(GHOST, GHOST, GHOST, GHOST, 120.0)["score"]
        self.assertLess(moving, still)

    def test_empty_attempt(self):
        self.assertEqual(score_attempt([], [], [], [])["score"], 0.0)


class TestMastery(unittest.TestCase):
    def test_needs_full_sample(self):
        self.assertFalse(mastery([90.0] * 9)["pass"])

    def test_one_lucky_mag_does_not_pass(self):
        self.assertFalse(mastery([40.0] * 9 + [100.0])["pass"])

    def test_consistent_passes(self):
        self.assertTrue(mastery([75.0] * 10)["pass"])


class TestLadder(unittest.TestCase):
    def test_advance_and_fallback(self):
        lad = Ladder()
        self.assertEqual(lad.record_gate(True), "next_two")
        lad.record_gate(False)
        self.assertEqual(lad.name, "next_two")
        self.assertEqual(lad.record_gate(False), "full_ghost")


class TestScenarios(unittest.TestCase):
    def test_rank_worst_first_filters_weak(self):
        spots = [{"id": 1, "severity": 5, "confidence": 0.9, "evidence": "x"},
                 {"id": 2, "severity": 9, "confidence": 0.2, "evidence": "x"},
                 {"id": 3, "severity": 8, "confidence": 0.8, "evidence": "y"},
                 {"id": 4, "severity": 10, "confidence": 1.0, "evidence": ""}]
        self.assertEqual([s["id"] for s in rank_scenarios(spots)], [3, 1])


class TestQueue(unittest.TestCase):
    def test_routines(self):
        self.assertTrue(queue_routine(3)["interruption_safe"])
        with self.assertRaises(ValueError):
            queue_routine(7)


if __name__ == "__main__":
    unittest.main()
