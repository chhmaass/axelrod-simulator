"""Strategy rules. Historical reconstructions adapted from Axelrod-Python 4.14.0."""

from math import sqrt
from random import Random

C, D = "C", "D"
PAYOFF = {(C, C): (3, 3), (C, D): (0, 5), (D, C): (5, 0), (D, D): (1, 1)}


class Player:
    def __init__(self, rng: Random):
        self.rng = rng

    def move(self, own: list[str], other: list[str]) -> str:
        raise NotImplementedError


class TitForTat(Player):
    def move(self, own, other):
        return other[-1] if other else C


class DefectOnly(Player):
    def move(self, own, other):
        return D


class CooperateOnly(Player):
    def move(self, own, other):
        return C


class RandomPlayer(Player):
    def move(self, own, other):
        return C if self.rng.random() < 0.5 else D


class Grudger(Player):
    def move(self, own, other):
        return D if D in other else C


class Grofman(Player):
    def move(self, own, other):
        if not own or own[-1] == other[-1]:
            return C
        return C if self.rng.random() < 2 / 7 else D


class Nydegger(Player):
    _codes = {1, 6, 7, 17, 22, 23, 26, 29, 30, 31, 33, 38, 39,
              45, 49, 54, 55, 58, 61}
    _outcomes = {(C, C): 0, (C, D): 2, (D, C): 1, (D, D): 3}

    def move(self, own, other):
        if len(other) == 2 and other == [D, C]:
            return D
        if len(other) < 3:
            return other[-1] if other else C
        code = sum(weight * self._outcomes[own[-offset], other[-offset]]
                   for offset, weight in enumerate((16, 4, 1), 1))
        return D if code in self._codes else C


class Shubik(Player):
    def __init__(self, rng):
        super().__init__(rng)
        self.penalty = 0
        self.remaining = 0

    def move(self, own, other):
        if self.remaining:
            self.remaining -= 1
            return D
        if other and own[-1] == C and other[-1] == D:
            self.penalty += 1
            self.remaining = self.penalty - 1
            return D
        return C


class SteinAndRapoport(Player):
    def __init__(self, rng):
        super().__init__(rng)
        self.suspects_random = False

    def move(self, own, other):
        turn = len(other) + 1
        if turn <= 4:
            return C
        if turn % 15 == 0:
            # Pearson chi-square for a 50/50 split, one degree of freedom.
            imbalance = 2 * other.count(C) - len(other)
            self.suspects_random = imbalance ** 2 / len(other) <= 3.841458820694124
        return D if self.suspects_random else other[-1]


class TidemanAndChieruzzi(Player):
    def __init__(self, rng):
        super().__init__(rng)
        self.penalty = 0
        self.remaining = 0
        self.lead = 0
        self.defections = 0
        self.last_reset = 0
        self.second_cooperation = False

    def move(self, own, other):
        if not other:
            return C
        last = other[-1]
        self.defections += last == D
        points, opponent_points = PAYOFF[own[-1], last]
        self.lead += points - opponent_points
        if self.second_cooperation:
            self.second_cooperation = False
            return C

        turn = len(other) + 1
        # The historical remaining-rounds check is omitted for an unknown end.
        enough_spacing = not self.last_reset or turn - self.last_reset >= 20
        unusual_count = abs(self.defections - len(other) / 2) >= 1.5 * sqrt(len(other))
        if enough_spacing and self.lead >= 10 and last == C and unusual_count:
            self.last_reset = turn
            self.penalty = self.remaining = self.defections = 0
            self.second_cooperation = True
            return C
        if self.remaining:
            self.remaining -= 1
            return D
        if last == D:
            self.penalty += 1
            self.remaining = self.penalty - 1
            return D
        return C


STRATEGIES = {
    "Tit for Tat": TitForTat,
    "Defect Only": DefectOnly,
    "Cooperate Only": CooperateOnly,
    "Random": RandomPlayer,
    "Tideman & Chieruzzi": TidemanAndChieruzzi,
    "Nydegger": Nydegger,
    "Grofman": Grofman,
    "Shubik": Shubik,
    "Stein & Rapoport": SteinAndRapoport,
    "Friedman / Grudger": Grudger,
}
