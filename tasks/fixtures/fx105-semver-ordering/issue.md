Upgrade check doesn't see version 1.10.0

We released 1.10.0, but clients on 1.9.2 are told they're up to date:

```python
>>> from versions import needs_upgrade, latest
>>> needs_upgrade("1.9.2", ["1.9.0", "1.9.2", "1.10.0"])
False
>>> latest(["1.0.0-rc.1", "1.0.0"])
'1.0.0-rc.1'
```

1.10.0 is newer than 1.9.2, and a final release (1.0.0) is newer than its release candidates
(1.0.0-rc.1). Constraints like `>=1.9.0` are wrong in the same way.
