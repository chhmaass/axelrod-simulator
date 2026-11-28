import unittest

from axelrod_simulator.config import Config
from axelrod_simulator.tournament import Tournament


class TournamentTests(unittest.TestCase):
    def test_discount_and_round_count(self):
        for w, expected in [(0, 3), (0.9, 8.13), (1, 9)]:
            config = Config(strategies=("Cooperate Only",), rounds=3, discount=w)
            tournament = Tournament(config)
            self.assertEqual(list(tournament.rounds()), [1, 2, 3])
            self.assertAlmostEqual(tournament.payoff_table()["Cooperate Only", "Cooperate Only"],
                                   expected)

    def test_pairings_advance_together(self):
        config = Config(strategies=("Tit for Tat", "Defect Only"), rounds=3)
        tournament = Tournament(config)
        self.assertEqual(len(tournament.matches), 3)
        for t in tournament.rounds():
            self.assertTrue(all(len(m.left_history) == len(m.right_history) == t
                                for m in tournament.matches))
        self.assertEqual(tournament.payoff_table()["Tit for Tat", "Defect Only"], 2)
        self.assertEqual(tournament.payoff_table()["Defect Only", "Tit for Tat"], 7)

    def test_seed_and_discount_are_independent(self):
        histories = []
        for discount in (0.9, 1):
            tournament = Tournament(Config(discount=discount))
            list(tournament.rounds())
            histories.append([(m.left_history, m.right_history) for m in tournament.matches])
        self.assertEqual(histories[0], histories[1])
