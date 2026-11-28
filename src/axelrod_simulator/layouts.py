"""Starting maps for the equal-share and invasion experiments."""

from math import ceil, isqrt

from .config import DEFECTOR, Config


def neighbors_for(rows, columns):
    return tuple(
        (((row - 1) % rows) * columns + col,
         row * columns + (col + 1) % columns,
         ((row + 1) % rows) * columns + col,
         row * columns + (col - 1) % columns)
        for row in range(rows) for col in range(columns)
    )


def starting_grid(config: Config, neighbors=None) -> tuple[str, ...]:
    rows, columns = config.rows, config.columns
    size = rows * columns
    rng = config.rng("starting map")
    if config.challenger is None:
        initial = list(config.strategies) * (size // len(config.strategies))
        rng.shuffle(initial)
        return tuple(initial)

    count = config.challenger_count
    if config.layout == "Random":
        positions = set(rng.sample(range(size), count))
    elif config.layout == "Isolated":
        pool = isolated_positions(rows, columns, rng)
        if count > len(pool):
            raise ValueError(f"Isolated supports at most {len(pool)} challenger cells on this grid.")
        positions = set(rng.sample(pool, count))
    elif config.layout == "Single block":
        positions = centered_block(rows, columns, count)
    else:
        if neighbors is None:
            neighbors = neighbors_for(rows, columns)
        positions = mixed_positions(rows, columns, count, neighbors, rng)

    return tuple(config.challenger if i in positions else DEFECTOR for i in range(size))


def isolated_positions(rows, columns, rng):
    # Use the shorter odd dimension for the alternating pattern when both
    # dimensions are odd. This lets the sequence wrap without a conflict.
    transpose = (rows % 2 and not columns % 2) or (
        rows % 2 and columns % 2 and rows < columns
    )
    height, width = (columns, rows) if transpose else (rows, columns)
    steps = [1] * ((height + (width if height % 2 else 0)) // 2)
    steps += [-1] * (height - len(steps))
    rng.shuffle(steps)
    shift = rng.randrange(width)
    offset = rng.randrange(height)
    positions = []
    for row, step in enumerate(steps):
        y = (row + offset) % height
        for x in range(0, 2 * (width // 2), 2):
            col = (x + shift) % width
            positions.append(col * columns + y if transpose else y * columns + col)
        shift += step
    return positions


def centered_block(rows, columns, count):
    width = min(columns, max(ceil(count / rows), isqrt(count - 1) + 1))
    height = ceil(count / width)
    top, left = (rows - height) // 2, (columns - width) // 2
    return {(top + i // width) * columns + left + i % width for i in range(count)}


def mixed_positions(rows, columns, count, neighbors, rng):
    size = rows * columns
    for _ in range(32):
        # Reserve a singleton and a connected group, then randomly partition
        # the remaining cells among additional groups.
        cuts = sorted(rng.sample(range(1, count - 2),
                                 rng.randrange(min(3, count - 3) + 1)))
        bounds = [0, *cuts, count - 3]
        groups = [b - a for a, b in zip(bounds, bounds[1:])]
        groups[0] += 2
        groups = sorted(groups, reverse=True) + [1]
        available = set(range(size))
        positions = set()
        for group_size in groups:
            if not available:
                break
            group = {rng.choice(sorted(available))}
            frontier = (set(neighbors[next(iter(group))]) & available) - group
            while frontier and len(group) < group_size:
                cell = rng.choice(sorted(frontier))
                group.add(cell)
                frontier.remove(cell)
                frontier.update((set(neighbors[cell]) & available) - group)
            if len(group) != group_size:
                break
            positions.update(group)
            available.difference_update(group)
            for cell in group:
                available.difference_update(neighbors[cell])
        else:
            return positions

    # A compact fallback keeps the isolated cell apart on crowded maps.
    group = centered_block(rows, columns, count - 1)
    free = set(range(size)) - group
    for cell in group:
        free.difference_update(neighbors[cell])
    if free:
        group.add(rng.choice(sorted(free)))
        dy, dx = rng.randrange(rows), rng.randrange(columns)
        return {((cell // columns + dy) % rows) * columns + (cell % columns + dx) % columns
                for cell in group}
    raise ValueError("Mixed clusters could not fit on this grid. Use fewer challenger cells or a larger grid.")
