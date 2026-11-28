from dataclasses import dataclass
from random import Random

from .strategies import STRATEGIES

DEFECTOR = "Defect Only"
LAYOUTS = ("Random", "Isolated", "Single block", "Mixed clusters")


@dataclass(frozen=True)
class Config:
    strategies: tuple[str, ...] = tuple(STRATEGIES)
    rows: int = 14
    columns: int = 20
    rounds: int = 150
    discount: float = 1.0
    seed: int = 42
    limit: int = 100

    challenger: str | None = None
    challenger_count: int = 9
    layout: str = "Mixed clusters"
    adoption: float = 1.0

    def __post_init__(self):
        if self.challenger is not None:
            if self.challenger not in STRATEGIES or self.challenger == DEFECTOR:
                raise ValueError("Choose a challenger other than Defect Only.")
            object.__setattr__(self, "strategies", (self.challenger, DEFECTOR))
            if not 1 <= self.challenger_count < self.rows * self.columns / 2:
                raise ValueError("The challenger must occupy at least one cell and less than half the grid.")
            if self.layout not in LAYOUTS:
                raise ValueError("Choose an invasion layout.")
            if self.layout == "Mixed clusters" and self.challenger_count < 3:
                raise ValueError("Mixed clusters requires at least three challenger cells.")
        if not 0 <= self.adoption <= 1:
            raise ValueError("Adoption probability must be between 0 and 1.")
        count = len(self.strategies)
        if not count or len(set(self.strategies)) != count:
            raise ValueError("Select at least one strategy, with no duplicates.")
        if any(name not in STRATEGIES for name in self.strategies):
            raise ValueError("Unknown strategy.")
        if not (3 <= self.rows <= 100 and 3 <= self.columns <= 100):
            raise ValueError("Rows and columns must each be between 3 and 100.")
        if self.challenger is None and self.rows * self.columns % count:
            raise ValueError("The cell count must divide evenly among the selected strategies.")
        if not 1 <= self.rounds <= 10_000:
            raise ValueError("Rounds per match must be between 1 and 10,000.")
        if not 0 <= self.discount <= 1:
            raise ValueError("The shadow of the future must be between 0 and 1.")
        if not 1 <= self.limit <= 10_000:
            raise ValueError("The generation limit must be between 1 and 10,000.")

    def rng(self, *parts: str) -> Random:
        return Random(repr((self.seed, *parts)))
