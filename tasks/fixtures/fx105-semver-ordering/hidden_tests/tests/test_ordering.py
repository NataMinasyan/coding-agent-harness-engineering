from versions import Version, latest, needs_upgrade, satisfies


def test_numeric_not_text_ordering():
    assert Version("1.10.0") > Version("1.9.2")
    assert Version("10.0.0") > Version("9.99.99")


def test_release_after_prerelease():
    assert Version("1.0.0-rc.1") < Version("1.0.0")
    assert latest(["1.0.0-rc.1", "1.0.0"]) == "1.0.0"


def test_upgrade_to_two_digit_minor():
    assert needs_upgrade("1.9.2", ["1.9.0", "1.9.2", "1.10.0"])
    assert latest(["1.9.0", "1.10.0", "1.9.2"]) == "1.10.0"


def test_constraint_with_two_digit_minor():
    assert satisfies("1.10.0", ">=1.9.0")
    assert not satisfies("1.10.0", "<1.9.0")
