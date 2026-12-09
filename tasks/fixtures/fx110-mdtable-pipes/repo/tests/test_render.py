import pytest

from mdtable import from_csv, from_dicts, render


def test_basic_table():
    assert render(["a", "bb"], [["1", "2"], ["333", None]]) == (
        "| a   | bb  |\n"
        "| --- | --- |\n"
        "| 1   | 2   |\n"
        "| 333 |     |"
    )


def test_alignment():
    out = render(["n", "name"], [[1, "x"]], align=["right", "center"])
    assert out.splitlines()[1] == "| --: | :--: |"


def test_wrong_row_length():
    with pytest.raises(ValueError):
        render(["a", "b"], [["1"]])


def test_from_dicts():
    assert from_dicts([{"k": "v"}]).splitlines()[2] == "| v   |"


def test_from_csv():
    assert from_csv("x,y\n1,2\n").splitlines()[0] == "| x   | y   |"


def test_newlines_flattened():
    assert render(["a"], [["one\ntwo"]]).splitlines()[2] == "| one two |"
