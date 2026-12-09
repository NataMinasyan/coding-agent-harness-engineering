from mdtable import from_csv, render


def test_pipe_in_cell_is_escaped_and_aligned():
    assert render(["flag", "meaning"], [["-o", "out|err"], ["-v", "verbose"]]) == (
        "| flag | meaning  |\n"
        "| ---- | -------- |\n"
        "| -o   | out\\|err |\n"
        "| -v   | verbose  |"
    )


def test_pipe_in_header():
    assert render(["a|b"], [["x"]]).splitlines()[0] == "| a\\|b |"


def test_pipe_from_csv():
    assert "\\|" in from_csv('cmd,help\nls,"list | files"\n')
