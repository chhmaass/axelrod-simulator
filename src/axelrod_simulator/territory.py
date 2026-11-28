"""Synchronous territorial updates driven by a fixed payoff table."""

from collections import Counter
from dataclasses import dataclass
from math import fsum, isclose

from .config import Config
from .layouts import neighbors_for, starting_grid
from .tournament import PayoffTable


def equal_scores(a: float, b: float) -> bool:
    # Ignore floating-point noise from discounting mathematically tied scores.
    return isclose(a, b, rel_tol=1e-12, abs_tol=1e-12)


@dataclass(frozen=True)
class Generation:
    prior_grid: tuple[str, ...]
    scores: tuple[float, ...]
    adopted_from: tuple[int | None, ...]
    changed: int
    deferred: frozenset[int]


class Territory:
    def __init__(self, config: Config, payoffs: PayoffTable, initial_grid=None):
        self.config = config
        self.payoffs = payoffs
        self.rng = config.rng("territorial tie-breaks")
        self.number = 0
        self.last: Generation | None = None

        self.adoption_rng = config.rng("adoption")
        self.neighbors = neighbors_for(config.rows, config.columns)
        self.grid = (starting_grid(config, self.neighbors)
                     if initial_grid is None else initial_grid)

    def counts(self) -> Counter:
        return Counter(self.grid)

    def scores(self) -> tuple[float, ...]:
        return tuple(
            fsum(self.payoffs[strategy, self.grid[n]] for n in self.neighbors[i]) / 4
            for i, strategy in enumerate(self.grid)
        )

    def eligible_neighbors(self, cell: int, scores: tuple[float, ...]) -> tuple[int, ...]:
        neighbors = self.neighbors[cell]
        best = max(scores[n] for n in neighbors)
        if best <= scores[cell] or equal_scores(best, scores[cell]):
            return ()
        return tuple(n for n in neighbors
                     if scores[n] > scores[cell] and not equal_scores(scores[n], scores[cell])
                     and equal_scores(best, scores[n]))

    def end_reason(self, scores: tuple[float, ...] | None = None) -> str | None:
        if self.config.adoption == 0:
            return "Adoption disabled"
        if scores is None:
            scores = self.scores()
        if not any(self.grid[n] != strategy
                   for cell, strategy in enumerate(self.grid)
                   for n in self.eligible_neighbors(cell, scores)):
            return "Stable map"
        if self.number >= self.config.limit:
            return "Generation limit reached"
        return None

    def step(self) -> Generation | None:
        scores = self.scores()
        if self.end_reason(scores):
            return None
        choices = []
        deferred = set()
        for cell in range(len(self.grid)):
            eligible = self.eligible_neighbors(cell, scores)
            source = (self.rng.choice(eligible) if len(eligible) > 1
                      else eligible[0] if eligible else None)
            if (source is not None and self.grid[source] != self.grid[cell]
                    and self.config.adoption < 1
                    and self.adoption_rng.random() >= self.config.adoption):
                deferred.add(cell)
                source = None
            choices.append(source)
        prior = self.grid
        self.grid = tuple(prior[i if source is None else source]
                          for i, source in enumerate(choices))
        self.number += 1
        self.last = Generation(prior, scores, tuple(choices),
                               sum(a != b for a, b in zip(prior, self.grid)),
                               frozenset(deferred))
        return self.last
