"""Every model call goes through CachedModel (ADR 0001, rule 5).

It is mini-swe-agent's text-based litellm model plus:
- a disk cache: key = hash(model name, messages, parameters, run number). The run number is in the
  key so that runs 2 and 3 of the same config make fresh calls instead of replaying run 1;
- throttling to the config's requests_per_minute, shared by all threads using the same model;
- a per-call log (cache hit, latency, tokens) that the runner sums into results.jsonl.

Retries with exponential backoff come from mini-swe-agent's query() (tenacity; 10 attempts,
4-60 s waits; MSWEA_MODEL_RETRY_STOP_AFTER_ATTEMPT changes the count). Each request has a
timeout (request_timeout_s), so a stalled request becomes a retry instead of a hang.
API base URL and key are passed per call and never stored in self.config, so they never reach a
saved trajectory.
"""

from __future__ import annotations

import hashlib
import json
import logging
import os
import threading
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import harness_lab  # noqa: F401  (configures mini-swe-agent before import)
import litellm
from minisweagent.models.litellm_model import LitellmModel
from minisweagent.models.litellm_textbased_model import LitellmTextbasedModel, LitellmTextbasedModelConfig
from minisweagent.models.utils.retry import retry

from harness_lab import REPO_ROOT

DEFAULT_CACHE_DIR = REPO_ROOT / "cache"
logger = logging.getLogger("harness_lab.model")


class CachedModelConfig(LitellmTextbasedModelConfig):
    run_id: int = 1
    cache_dir: Path = DEFAULT_CACHE_DIR
    requests_per_minute: float = 0.0
    # Seconds one API request may take before it is abandoned and retried by query()'s retry loop.
    # Without it a stalled request can hang until the task's wall-time limit (seen in the pilot:
    # one Lightning call took 960 s for 76 tokens). Legitimate long answers took up to ~190 s
    # (11k+ reasoning tokens), so keep this well above that. Not part of the cache key.
    request_timeout_s: float = 300.0


class _Throttle:
    """At most `rpm` call starts per minute per model name, across threads."""

    _locks: dict[str, threading.Lock] = {}
    _last: dict[str, float] = {}
    _guard = threading.Lock()

    @classmethod
    def wait(cls, model_name: str, rpm: float) -> None:
        if rpm <= 0:
            return
        with cls._guard:
            lock = cls._locks.setdefault(model_name, threading.Lock())
        with lock:
            gap = 60.0 / rpm
            now = time.monotonic()
            wait_for = cls._last.get(model_name, 0.0) + gap - now
            if wait_for > 0:
                time.sleep(wait_for)
            cls._last[model_name] = time.monotonic()


def cache_key(model_name: str, messages: list[dict], params: dict[str, Any], run_id: int) -> str:
    payload = {"model": model_name, "messages": messages, "params": params, "run_id": run_id}
    blob = json.dumps(payload, sort_keys=True, default=str, ensure_ascii=False)
    return hashlib.sha256(blob.encode()).hexdigest()


class CachedModel(LitellmTextbasedModel):
    def __init__(self, *, secrets: dict[str, str] | None = None, **kwargs):
        # LitellmTextbasedModel.__init__ hard-codes its config class; go one level up.
        LitellmModel.__init__(self, config_class=CachedModelConfig, **kwargs)
        self._secrets = dict(secrets or {})
        self.call_log: list[dict[str, Any]] = []

    # --- the one place a request leaves the machine -------------------------------------
    def _query(self, messages: list[dict[str, str]], **kwargs):
        params = self.config.model_kwargs | kwargs
        key = cache_key(self.config.model_name, messages, params, self.config.run_id)
        path = Path(self.config.cache_dir) / key[:2] / f"{key}.json"

        if path.exists():
            entry = json.loads(path.read_text())
            response = litellm.ModelResponse(**entry["response"])
            self._log(response, cache_hit=True, latency_s=entry.get("latency_s", 0.0))
            return response

        _Throttle.wait(self.config.model_name, self.config.requests_per_minute)
        t0 = time.perf_counter()
        response = litellm.completion(
            model=self.config.model_name,
            messages=messages,
            timeout=self.config.request_timeout_s,
            max_retries=0,  # the OpenAI client would silently retry a timeout ~3x; query() retries visibly
            **params,
            **self._secrets,
        )
        latency = time.perf_counter() - t0

        path.parent.mkdir(parents=True, exist_ok=True)
        tmp = path.with_suffix(f".{os.getpid()}.{threading.get_ident()}.tmp")
        tmp.write_text(
            json.dumps(
                {
                    "model": self.config.model_name,
                    "run_id": self.config.run_id,
                    "created": datetime.now(timezone.utc).isoformat(),
                    "latency_s": latency,
                    "params": params,
                    "messages": messages,
                    "response": response.model_dump(),
                },
                default=str,
            )
        )
        tmp.replace(path)  # atomic: a crash never leaves a half-written cache entry
        self._log(response, cache_hit=False, latency_s=latency)
        return response

    def _log(self, response, *, cache_hit: bool, latency_s: float) -> None:
        usage = getattr(response, "usage", None)
        self.call_log.append(
            {
                "cache_hit": cache_hit,
                "latency_s": latency_s,
                "prompt_tokens": getattr(usage, "prompt_tokens", 0) or 0,
                "completion_tokens": getattr(usage, "completion_tokens", 0) or 0,
            }
        )

    # --- plain-text call for harness steps that expect no command (e.g. planning) -------
    def complete_text(self, messages: list[dict]) -> str:
        prepared = self._prepare_messages_for_api(messages)
        for attempt in retry(logger=logger, abort_exceptions=self.abort_exceptions):
            with attempt:
                response = self._query(prepared)
        return response.choices[0].message.content or ""

    def stats(self) -> dict[str, Any]:
        log = self.call_log
        return {
            "model_calls": len(log),
            "api_calls": sum(not c["cache_hit"] for c in log),
            "cache_hits": sum(c["cache_hit"] for c in log),
            "prompt_tokens": sum(c["prompt_tokens"] for c in log),
            "completion_tokens": sum(c["completion_tokens"] for c in log),
            "model_latency_s": round(sum(c["latency_s"] for c in log), 3),
        }

