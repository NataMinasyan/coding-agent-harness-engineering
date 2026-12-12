"dependency cycle detected" for a build file with no cycle

This build file fails, although nothing depends on itself:

```
@core: utils log
utils:
log:
app: @core utils
```

```python
>>> from buildgraph import load, build_order
>>> build_order(load(open("BUILD").read()))
buildgraph.plan.CycleError: dependency cycle detected among: app
```

If I write `app: @core` (without repeating `utils`) it works and builds utils, log, app. Listing a
dependency that a group already includes shouldn't matter. Real cycles must still be reported.
