import heapq
import itertools

from jobs.job import Job


class JobQueue:
    """Highest priority first; equal priorities in submission order."""

    def __init__(self):
        self._heap = []
        self._counter = itertools.count()
        self.jobs: list[Job] = []

    def submit(self, name: str, priority: int = 0, tags: list[str] | None = None) -> Job:
        job = Job(name, priority) if tags is None else Job(name, priority, list(tags))
        heapq.heappush(self._heap, (-priority, next(self._counter), job))
        self.jobs.append(job)
        return job

    def pop(self) -> Job:
        _, _, job = heapq.heappop(self._heap)
        self.jobs.remove(job)
        return job

    def with_tag(self, label: str) -> list[Job]:
        return [j for j in self.jobs if label in j.tags]

    def __len__(self):
        return len(self._heap)
