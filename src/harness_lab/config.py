"""Load model and harness configs.

- A model config names the .env variables holding its base URL and key; the values are read
  here and kept OUT of every config object that gets saved (see ModelSpec.secrets).
- A harness config may `extends:` another file; the child is deep-merged over the parent.
"""

from __future__ import annotations

import copy
import os
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import yaml
from dotenv import load_dotenv

from harness_lab import REPO_ROOT

load_dotenv(REPO_ROOT / ".env")


def deep_merge(base: dict, override: dict) -> dict:
    out = copy.deepcopy(base)
    for k, v in override.items():
        if isinstance(v, dict) and isinstance(out.get(k), dict):
            out[k] = deep_merge(out[k], v)
        else:
            out[k] = copy.deepcopy(v)
    return out


def _read_yaml(path: Path) -> dict:
    data = yaml.safe_load(path.read_text()) or {}
    if not isinstance(data, dict):
        raise ValueError(f"{path}: expected a mapping at the top level")
    return data


@dataclass
class ModelSpec:
    name: str
    model_name: str
    model_kwargs: dict[str, Any]
    requests_per_minute: float
    pinned_on: str | None
    secrets: dict[str, str] = field(repr=False)  # api_base / api_key: never saved anywhere

    def public(self) -> dict:
        """Everything safe to write into results/meta.json."""
        return {
            "name": self.name,
            "model_name": self.model_name,
            "model_kwargs": self.model_kwargs,
            "requests_per_minute": self.requests_per_minute,
            "pinned_on": self.pinned_on,
        }


def load_model(path: str | Path) -> ModelSpec:
    path = Path(path)
    d = _read_yaml(path)
    if "REPLACE_WITH" in d["model_name"]:
        raise ValueError(f"{path}: model_name is still a placeholder. Pin the exact model ID first.")
    secrets = {}
    for key, env_field in (("api_base", "api_base_env"), ("api_key", "api_key_env")):
        var = d.get(env_field)
        if var:
            value = os.getenv(var)
            if not value:
                raise ValueError(f"{path}: environment variable {var} is not set (add it to .env)")
            secrets[key] = value
    return ModelSpec(
        name=d.get("name", path.stem),
        model_name=d["model_name"],
        model_kwargs=d.get("model_kwargs", {}) or {},
        requests_per_minute=float(d.get("requests_per_minute", 0) or 0),
        pinned_on=str(d["pinned_on"]) if d.get("pinned_on") else None,
        secrets=secrets,
    )


@dataclass
class HarnessSpec:
    name: str
    agent_class: str
    tools: list[str]
    agent: dict[str, Any]
    environment: dict[str, Any]
    model: dict[str, Any]
    resolved: dict[str, Any]  # the full merged config, saved into meta.json


def _resolve_harness(path: Path, seen: tuple[Path, ...] = ()) -> dict:
    path = path.resolve()
    if path in seen:
        raise ValueError(f"circular 'extends' at {path}")
    d = _read_yaml(path)
    parent = d.pop("extends", None)
    if parent:
        base = _resolve_harness(path.parent / parent, seen + (path,))
        d = deep_merge(base, d)
    return d


def load_harness(path: str | Path) -> HarnessSpec:
    path = Path(path)
    d = _resolve_harness(path)
    d["name"] = _read_yaml(path).get("name", path.stem)  # the child's own name, not the parent's
    return HarnessSpec(
        name=d["name"],
        agent_class=d.get("agent_class", "default"),
        tools=list(d.get("tools") or []),
        agent=d.get("agent", {}),
        environment=d.get("environment", {}),
        model=d.get("model", {}),
        resolved=d,
    )
