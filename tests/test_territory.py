import unittest
from unittest.mock import Mock

from axelrod_simulator.config import Config
from axelrod_simulator.territory import Territory
from axelrod_simulator.tournament import Tournament

A, B = "Cooperate Only", "Defect Only"


class TerritoryTests(unittest.TestCase):
    def test_equal_start_and_reproducibility(self):
        config = Config()
        tournament = Tournament(config)
        list(tournament.rounds())
        payoffs = tournament.payoff_table()
        first, second = Territory(config, payoffs), Territory(config, payoffs)
        self.assertEqual(set(first.counts().values()), {28})
        self.assertEqual(len(first.counts()), 10)
        self.assertEqual(first.grid, second.grid)
        for _ in range(config.limit):
            result = first.step()
            self.assertEqual(result, second.step())
            self.assertEqual(first.grid, second.grid)
            if result is None:
                break

    def test_wraparound_and_simultaneous_adoption(self):
        config = Config(strategies=(A, B), rows=3, columns=4)
        run = Territory(config, {(A, A): 1, (A, B): 1, (B, A): 5, (B, B): 5})
        run.grid = (B,) + (A,) * 11
        self.assertEqual(run.neighbors[0], (8, 1, 4, 3))
        generation = run.step()
        self.assertEqual(generation.changed, 4)
        self.assertEqual({i for i, name in enumerate(run.grid) if name == B},
                         {0, 1, 3, 4, 8})

    def test_stability_checks_possible_tie_breaks(self):
        config = Config(strategies=(A, B), rows=3, columns=4)
        run = Territory(config, {(A, A): 1, (A, B): 1, (B, A): 1, (B, B): 1})
        run.grid = (A, A, A, B, A, A, A, A, A, A, A, A)
        scores = (1, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2)
        run.scores = Mock(return_value=scores)
        run.rng.choice = Mock(return_value=1)
        self.assertEqual(set(run.eligible_neighbors(0, scores)), {8, 1, 4, 3})
        self.assertEqual(run.step().changed, 0)
        self.assertIsNone(run.end_reason())
