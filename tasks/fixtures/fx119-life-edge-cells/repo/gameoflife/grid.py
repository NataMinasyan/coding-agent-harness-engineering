def in_bounds(grid, row, col):
    return 0 < row < len(grid) - 1 and 0 < col < len(grid[0]) - 1


def neighbours(grid, row, col):
    """Values of the (up to eight) cells around (row, col)."""
    values = []
    for dr in (-1, 0, 1):
        for dc in (-1, 0, 1):
            if (dr, dc) != (0, 0) and in_bounds(grid, row + dr, col + dc):
                values.append(grid[row + dr][col + dc])
    return values
