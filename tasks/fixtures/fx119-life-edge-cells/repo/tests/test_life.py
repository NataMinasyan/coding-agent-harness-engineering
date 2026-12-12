from gameoflife.life import step


def blank(n):
    return [[0] * n for _ in range(n)]


def test_empty_grid_stays_empty():
    assert step(blank(3)) == blank(3)


def test_lone_cell_dies():
    grid = blank(5)
    grid[2][2] = 1
    assert step(grid) == blank(5)


def test_block_is_stable_in_the_middle():
    grid = blank(6)
    for r, c in [(2, 2), (2, 3), (3, 2), (3, 3)]:
        grid[r][c] = 1
    assert step(grid) == grid


def test_blinker_in_the_middle_flips():
    grid = blank(5)
    grid[2][1] = grid[2][2] = grid[2][3] = 1
    expected = blank(5)
    expected[1][2] = expected[2][2] = expected[3][2] = 1
    assert step(grid) == expected
