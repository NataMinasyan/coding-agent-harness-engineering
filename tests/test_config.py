import pytest

from harness_lab import REPO_ROOT
from harness_lab.config import deep_merge, load_harness, load_model

HARNESS = REPO_ROOT / "configs" / "harness"


def test_deep_merge_overrides_leaves_only():
    assert deep_merge({"a": {"x": 1, "y": 2}, "b": 1}, {"a": {"y": 3}}) == {"a": {"x": 1, "y": 3}, "b": 1}


def test_variant_changes_only_its_setting():
    base, short = load_harness(HARNESS / "baseline.yaml"), load_harness(HARNESS / "budget-15.yaml")
    assert short.name == "budget-15"
    assert short.agent["step_limit"] == 15
    assert {k: v for k, v in short.agent.items() if k != "step_limit"} == \
           {k: v for k, v in base.agent.items() if k != "step_limit"}
    assert short.model == base.model and short.environment == base.environment


def test_unpinned_model_is_refused(tmp_path):
    cfg = tmp_path / "m.yaml"
    cfg.write_text("name: m\nmodel_name: openai/REPLACE_WITH_EXACT_MODEL_ID\n")
    with pytest.raises(ValueError, match="placeholder"):
        load_model(cfg)


@pytest.mark.parametrize("name", ["nemotron-ultra", "nemotron-lightning"])
def test_experiment_models_are_pinned(name):
    import yaml
    d = yaml.safe_load((REPO_ROOT / "configs" / "models" / f"{name}.yaml").read_text())
    assert "REPLACE_WITH" not in d["model_name"] and d["pinned_on"]


@pytest.mark.parametrize("path", sorted(HARNESS.glob("*.yaml")), ids=lambda p: p.stem)
def test_every_harness_variant_loads(path):
    from harness_lab.agents import AGENT_CLASSES
    h = load_harness(path)
    assert h.name == path.stem and h.agent_class in AGENT_CLASSES


def test_missing_key_is_refused(tmp_path, monkeypatch):
    monkeypatch.delenv("SOME_MISSING_KEY", raising=False)
    cfg = tmp_path / "m.yaml"
    cfg.write_text("name: m\nmodel_name: openai/x\napi_key_env: SOME_MISSING_KEY\n")
    with pytest.raises(ValueError, match="SOME_MISSING_KEY"):
        load_model(cfg)
