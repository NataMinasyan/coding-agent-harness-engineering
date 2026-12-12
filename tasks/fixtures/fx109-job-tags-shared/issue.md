Tagging one job tags every other job too

I submit a few jobs without tags, then tag one of them "urgent". Now filtering by "urgent"
returns all of them:

```python
>>> from jobs import JobQueue
>>> q = JobQueue()
>>> a = q.submit("backup"); b = q.submit("report"); c = q.submit("cleanup")
>>> b.tag("urgent")
>>> [j.name for j in q.with_tag("urgent")]
['backup', 'report', 'cleanup']
```

Only "report" should be returned. Jobs submitted with explicit tags seem fine.
