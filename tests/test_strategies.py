import unittest

from axelrod_simulator.config import Config
from axelrod_simulator.tournament import Tournament


class StrategyTests(unittest.TestCase):
    def test_opening_against_defect_only(self):
        expected = {
            "Tit for Tat": "CDDDD",
            "Cooperate Only": "CCCCC",
            "Random": None,
            "Tideman & Chieruzzi": "CDDDD",
            "Nydegger": "CDDCC",
            "Grofman": None,
            "Shubik": "CDCDD",
            "Stein & Rapoport": "CCCCD",
            "Friedman / Grudger": "CDDDD",
        }
        for name, opening in expected.items():
            with self.subTest(strategy=name):
                tournament = Tournament(Config(strategies=("Defect Only", name), rounds=5))
                list(tournament.rounds())
                match = next(m for m in tournament.matches if m.names[0] != m.names[1])
                moves = match.left_history if match.names[0] == name else match.right_history
                self.assertEqual(len(moves), 5)
                self.assertLessEqual(set(moves), {"C", "D"})
                if opening is not None:
                    self.assertEqual("".join(moves), opening)
