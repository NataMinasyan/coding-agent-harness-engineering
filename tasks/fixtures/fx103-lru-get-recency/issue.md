The LRU cache evicts the key we use the most

We wrap an expensive lookup with `@memoize(maxsize=2)`. The key we hit constantly keeps getting
recomputed while rarely used keys stay cached. Minimal example:

```python
>>> from cachelib import LRUCache
>>> c = LRUCache(2)
>>> c.put("a", 1); c.put("b", 2)
>>> c.get("a")       # use "a"
1
>>> c.put("c", 3)    # should evict "b", the least recently used
>>> "a" in c
False
```

I expected "a" to stay and "b" to go. It looks like it evicts in insertion order.
