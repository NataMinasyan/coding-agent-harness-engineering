import pytest

from cachelib import LRUCache, memoize


def test_evicts_oldest_when_unused():
    c = LRUCache(2)
    c.put("a", 1)
    c.put("b", 2)
    c.put("c", 3)
    assert "a" not in c and "b" in c and "c" in c


def test_put_existing_key_refreshes_it():
    c = LRUCache(2)
    c.put("a", 1)
    c.put("b", 2)
    c.put("a", 10)
    c.put("c", 3)
    assert c.get("a") == 10 and "b" not in c


def test_stats():
    c = LRUCache(1)
    c.put("a", 1)
    c.get("a")
    c.get("zzz")
    c.put("b", 2)
    assert (c.stats.hits, c.stats.misses, c.stats.evictions) == (1, 1, 1)
    assert c.stats.hit_rate == 0.5


def test_bad_capacity():
    with pytest.raises(ValueError):
        LRUCache(0)


def test_memoize_caches():
    calls = []

    @memoize(maxsize=4)
    def square(x):
        calls.append(x)
        return x * x

    assert square(3) == 9 and square(3) == 9
    assert calls == [3]
