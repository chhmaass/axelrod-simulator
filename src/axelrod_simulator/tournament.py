"""Run all pairings in lockstep and compute discounted payoffs."""

from collections.abc import Iterator
from dataclasses import dataclass, field
from itertools import combinations_with_replacement

from .config import Config
from .strategies import PAYOFF, STRATEGIES, Player

PayoffTable = dict[tuple[str, str], float]


@dataclass
class Match:
    names: tuple[str, str]
    left: Player
    right: Player
    left_history: list[str] = field(default_factory=list)
    right_history: list[str] = field(default_factory=list)
    left_score: float = 0.0
    right_score: float = 0.0

    def play_round(self, weight: float):
        left_move = self.left.move(self.left_history, self.right_history)
        right_move = self.right.move(self.right_history, self.left_history)
        self.left_history.append(left_move)
        self.right_history.append(right_move)
        left_points, right_points = PAYOFF[left_move, right_move]
        self.left_score += weight * left_points
        self.right_score += weight * right_points


class Tournament:
    def __init__(self, config: Config):
        self.config = config
        self.matches = [
            Match((a, b), STRATEGIES[a](config.rng("match", a, b, "left")),
                  STRATEGIES[b](config.rng("match", a, b, "right")))
            for a, b in combinations_with_replacement(sorted(config.strategies), 2)
        ]
        self.completed_rounds = 0

    def rounds(self) -> Iterator[int]:
        while self.completed_rounds < self.config.rounds:
            weight = self.config.discount ** self.completed_rounds
            for match in self.matches:
                match.play_round(weight)
            self.completed_rounds += 1
            yield self.completed_rounds

    def payoff_table(self) -> PayoffTable:
        if self.completed_rounds != self.config.rounds:
            raise RuntimeError("The tournament is still in progress.")
        table = {}
        for match in self.matches:
            a, b = match.names
            if a == b:
                table[a, a] = (match.left_score + match.right_score) / 2
            else:
                table[a, b] = match.left_score
                table[b, a] = match.right_score
        return table
