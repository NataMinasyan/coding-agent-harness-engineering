APP_DEBUG=false still turns debug mode on

We deploy with `APP_DEBUG=false` but the app starts in debug mode. `APP_DEBUG=0` does the same.

```python
>>> from appconfig import load
>>> load({"APP_DEBUG": "false"})["debug"]
True
```

Other overrides (port, workers, log level) work. Boolean settings should understand the usual
spellings: true/false, 1/0, yes/no, on/off, in any case.
