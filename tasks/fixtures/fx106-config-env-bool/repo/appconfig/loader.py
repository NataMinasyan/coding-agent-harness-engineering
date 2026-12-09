import os

from appconfig.coerce import coerce
from appconfig.defaults import DEFAULTS

PREFIX = "APP_"


def load(env: dict[str, str] | None = None) -> dict:
    """Defaults overridden by APP_<KEY> variables from `env` (default: os.environ)."""
    env = os.environ if env is None else env
    config = dict(DEFAULTS)
    for key, default in DEFAULTS.items():
        raw = env.get(PREFIX + key.upper())
        if raw is not None:
            config[key] = coerce(raw, default)
    return config
