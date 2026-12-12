from gameoflife.grid import neighbours


def step(grid):
    """One generation of Conway's Game of Life; cells outside the grid are dead."""
    new = []
    for r, row in enumerate(grid):
        new_row = []
        for c, alive in enumerate(row):
            count = sum(neighbours(grid, r, c))
            new_row.append(1 if count == 3 or (alive and count == 2) else 0)
        new.append(new_row)
    return new
