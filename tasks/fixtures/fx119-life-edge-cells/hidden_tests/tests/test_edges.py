from gameoflife.grid import neighbours
from gameoflife.life import step


def test_corner_cell_sees_its_three_neighbours():
    grid = [[1, 2], [3, 4]]
    assert sorted(neighbours(grid, 0, 0)) == [2, 3, 4]


def test_blinker_touching_the_edge_flips():
    grid = [[0, 0, 0], [1, 1, 1], [0, 0, 0]]
    assert step(grid) == [[0, 1, 0], [0, 1, 0], [0, 1, 0]]


def test_block_in_a_corner_is_stable():
    grid = [[0] * 4 for _ in range(4)]
    for r, c in [(0, 0), (0, 1), (1, 0), (1, 1)]:
        grid[r][c] = 1
    assert step(grid) == grid
