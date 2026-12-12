import functools

from cachelib.lru import LRUCache

_MISSING = object()


def memoize(maxsize: int = 128):
    def decorator(fn):
        cache = LRUCache(maxsize)

        @functools.wraps(fn)
        def wrapper(*args):
            value = cache.get(args, _MISSING)
            if value is _MISSING:
                value = fn(*args)
                cache.put(args, value)
            return value

        wrapper.cache = cache
        return wrapper

    return decorator
