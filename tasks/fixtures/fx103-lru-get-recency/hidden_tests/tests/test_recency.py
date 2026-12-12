from cachelib import LRUCache, memoize


def test_get_marks_key_as_recently_used():
    c = LRUCache(2)
    c.put("a", 1)
    c.put("b", 2)
    assert c.get("a") == 1
    c.put("c", 3)
    assert "a" in c and "b" not in c and "c" in c


def test_hot_key_survives_many_inserts():
    c = LRUCache(3)
    c.put("hot", 0)
    for i in range(10):
        c.get("hot")
        c.put(i, i)
    assert c.get("hot") == 0


def test_memoize_keeps_hot_argument():
    calls = []

    @memoize(maxsize=2)
    def f(x):
        calls.append(x)
        return x

    f(1); f(2); f(1); f(3); f(1)
    assert calls == [1, 2, 3]
