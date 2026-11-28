import unittest
from dataclasses import replace
from random import Random
from unittest.mock import Mock

from axelrod_simulator.config import DEFECTOR, LAYOUTS, Config
from axelrod_simulator.layouts import isolated_positions, neighbors_for, starting_grid
from axelrod_simulator.territory import Territory
from axelrod_simulator.tournament import Tournament

CHALLENGER = "Tit for Tat"


def positions(config):
    return {i for i, name in enumerate(starting_grid(config)) if name == config.challenger}


def component_sizes(cells, neighbors):
    remaining = set(cells)
    sizes = []
    while remaining:
        queue = [remaining.pop()]
        for cell in queue:
            attached = remaining.intersection(neighbors[cell])
            queue.extend(attached)
            remaining.difference_update(attached)
        sizes.append(len(queue))
    return sorted(sizes)


class InvasionTests(unittest.TestCase):
    def setUp(self):
        self.config = Config(challenger=CHALLENGER)
        self.neighbors = neighbors_for(14, 20)

    def test_all_presets_and_independence(self):
        for layout in LAYOUTS:
            config = replace(self.config, layout=layout)
            occupied = positions(config)
            self.assertEqual(len(occupied), 9)
            self.assertEqual(occupied, positions(replace(
                config, challenger="Cooperate Only", discount=0.9, adoption=0.25)))
            self.assertEqual(starting_grid(config).count(DEFECTOR), 271)
        self.assertEqual(positions(replace(self.config, layout="Single block")),
                         {r * 20 + c for r in range(5, 8) for c in range(8, 11)})
        self.assertEqual(component_sizes(positions(replace(self.config, layout="Isolated")),
                                         self.neighbors), [1] * 9)

    def test_isolated_layout_wraps_on_odd_and_even_grids(self):
        for rows in range(3, 10):
            for columns in range(3, 10):
                neighbors = neighbors_for(rows, columns)
                pool = set(isolated_positions(rows, columns, Random(42)))
                self.assertTrue(all(not pool.intersection(neighbors[cell]) for cell in pool))

    def test_mixed_has_groups_and_varies_with_seed(self):
        for count in (3, 9, 12, 80):
            splits = set()
            for seed in range(8):
                config = replace(self.config, challenger_count=count, seed=seed)
                cells = positions(config)
                split = component_sizes(cells, self.neighbors)
                self.assertEqual(len(cells), count)
                self.assertEqual(split[0], 1)
                self.assertGreater(split[-1], 1)
                splits.add(tuple(split))
            if count == 12:
                self.assertGreater(len(splits), 1)

    def test_invalid_invasion_counts(self):
        for count in (0, 2, 140):
            with self.assertRaises(ValueError):
                replace(self.config, challenger_count=count)
        with self.assertRaisesRegex(ValueError, "Isolated supports"):
            starting_grid(replace(self.config, layout="Isolated", rows=3, columns=3,
                                  challenger_count=4))

    def test_probability_zero_and_quiet_generation(self):
        config = replace(self.config, layout="Single block")
        tournament = Tournament(config)
        list(tournament.rounds())
        payoffs = tournament.payoff_table()
        frozen = Territory(replace(config, adoption=0), payoffs)
        self.assertIsNone(frozen.step())
        self.assertEqual(frozen.end_reason(), "Adoption disabled")
        slow = Territory(replace(config, adoption=0.25), payoffs)
        slow.adoption_rng.random = Mock(return_value=1)
        quiet = slow.step()
        self.assertEqual(quiet.changed, 0)
        self.assertTrue(quiet.deferred)
        self.assertIsNone(slow.end_reason())
        slow.adoption_rng.random = Mock(return_value=0)
        self.assertGreater(slow.step().changed, 0)

    def test_probability_reproducibility(self):
        config = replace(self.config, adoption=0.25)
        tournament = Tournament(config)
        list(tournament.rounds())
        first, second = (Territory(config, tournament.payoff_table()) for _ in range(2))
        for _ in range(8):
            self.assertEqual(first.step(), second.step())
            self.assertEqual(first.grid, second.grid)
