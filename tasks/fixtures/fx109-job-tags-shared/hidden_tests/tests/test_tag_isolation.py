from jobs import Job, JobQueue


def test_untagged_jobs_do_not_share_tags():
    q = JobQueue()
    q.submit("backup")
    b = q.submit("report")
    q.submit("cleanup")
    b.tag("urgent")
    assert [j.name for j in q.with_tag("urgent")] == ["report"]


def test_job_objects_are_independent():
    a, b = Job("a"), Job("b")
    a.tag("x")
    assert b.tags == []
