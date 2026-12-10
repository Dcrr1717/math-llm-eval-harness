"""Model config and request-parameter tests. No API key needed."""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from src.harness.models import (  # noqa: E402
    BUDGET_RESERVE,
    ModelSpec,
    load_model_specs,
    thinking_param,
)


def _spec(mode: str, max_tokens: int = 16000) -> ModelSpec:
    return ModelSpec("x", "claude-x", "X", 1.0, 1.0, max_tokens, thinking=mode)


def test_config_loads_every_generation():
    specs = load_model_specs()
    # November baseline aliases keep working
    assert specs["opus"].id == "claude-opus-5-5"
    assert specs["sonnet"].id == "claude-sonnet-5-5"
    assert specs["haiku"].id == "claude-haiku-5-5"
    # December additions
    assert specs["fable52"].id == "claude-fable-5-2"
    assert specs["opus5"].id == "claude-opus-5"
    assert specs["sonnet5"].id == "claude-sonnet-5"
    assert specs["haiku45"].id == "claude-haiku-4-5"
    assert specs["opus48"].id == "claude-opus-4-8"
    assert specs["sonnet46"].id == "claude-sonnet-4-6"
    for s in specs.values():
        assert s.price_in > 0 and s.price_out > 0 and s.max_tokens > 0


def test_thinking_modes_match_api_generations():
    specs = load_model_specs()
    # Claude 5 / 5.5 / Fable: adaptive by default, parameter omitted
    for a in ("opus", "sonnet", "haiku", "fable52", "opus5", "sonnet5"):
        assert specs[a].thinking == "default"
        assert thinking_param(specs[a]) is None
    # Claude 4.6 - 4.8: adaptive must be sent explicitly
    for a in ("opus48", "sonnet46"):
        assert thinking_param(specs[a]) == {"type": "adaptive"}
    # Claude 4.5: budget_tokens below max_tokens, no adaptive
    p = thinking_param(specs["haiku45"])
    assert p["type"] == "enabled"
    assert 1024 <= p["budget_tokens"] < specs["haiku45"].max_tokens


def test_budget_tracks_max_tokens_override():
    p = thinking_param(_spec("budget", 64000))
    assert p == {"type": "enabled", "budget_tokens": 64000 - BUDGET_RESERVE}
    # never below the API minimum
    assert thinking_param(_spec("budget", 2000))["budget_tokens"] == 1024


def test_explicit_flag_only_affects_default_models():
    assert thinking_param(_spec("default"), explicit=True) == {"type": "adaptive"}
    assert thinking_param(_spec("adaptive"), explicit=True) == {"type": "adaptive"}
    # a budget model must never be sent `adaptive` (400 on Claude 4.5)
    assert thinking_param(_spec("budget"), explicit=True)["type"] == "enabled"


def test_unknown_thinking_mode_rejected(tmp_path, monkeypatch):
    import src.harness.models as m

    bad = tmp_path / "models.yaml"
    bad.write_text(
        "x:\n  id: claude-x\n  price_in_per_mtok: 1\n  price_out_per_mtok: 1\n"
        "  thinking: sometimes\n",
        encoding="utf-8",
    )
    monkeypatch.setattr(m, "CONFIG", bad)
    with pytest.raises(ValueError):
        m.load_model_specs()
