from jobs import Job, JobQueue


def test_priority_order():
    q = JobQueue()
    q.submit("low", 1)
    q.submit("high", 5)
    q.submit("mid", 3)
    assert [q.pop().name for _ in range(3)] == ["high", "mid", "low"]


def test_fifo_for_equal_priority():
    q = JobQueue()
    for name in "abc":
        q.submit(name)
    assert [q.pop().name for _ in range(3)] == ["a", "b", "c"]


def test_explicit_tags():
    q = JobQueue()
    q.submit("a", tags=["nightly"])
    q.submit("b", tags=["adhoc"])
    assert [j.name for j in q.with_tag("nightly")] == ["a"]


def test_tag_and_untag():
    j = Job("x", tags=["a"])
    j.tag("b")
    j.tag("b")
    j.untag("a")
    assert j.tags == ["b"]
