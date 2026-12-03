"""Gemini Edition must keep provider defaults consistent across launch paths."""
from pathlib import Path
from types import SimpleNamespace

import pytest

pytestmark = pytest.mark.stdlib_only
ROOT = Path(__file__).resolve().parents[2]


def test_environment_example_selects_google_ai_studio_gemini():
    env = (ROOT / "env.example").read_text(encoding="utf-8")
    assert "LLM_PROVIDER=gemini" in env
    assert "API_GEMINI_API_KEY=" in env
    assert "API_MODEL_NAME=gemini-3.8-flash" in env


@pytest.mark.parametrize("compose_name", ["docker-compose.yml", "docker-compose.dev.yml"])
def test_compose_does_not_override_gemini_edition_defaults(compose_name):
    compose = (ROOT / compose_name).read_text(encoding="utf-8")
    assert "${LLM_PROVIDER:-gemini}" in compose
    assert "${API_MODEL_NAME:-gemini-3.8-flash}" in compose
    assert "${API_GEMINI_API_KEY:-}" in compose
    assert "${LLM_PROVIDER:-dashscope}" not in compose
    assert "${API_MODEL_NAME:-qwen-plus}" not in compose


def test_project_config_can_read_the_active_gemini_provider(monkeypatch, tmp_path):
    from backend.services import config_manager

    class FakeManager:
        current_provider = SimpleNamespace(api_key="gemini-test-key")

        def get_current_provider_info(self):
            return {"provider": "gemini", "model": "gemini-3.8-flash", "available": True}

    monkeypatch.setattr(config_manager, "getattr", getattr, raising=False)
    monkeypatch.setitem(__import__("sys").modules, "backend.core.llm_manager", SimpleNamespace(
        get_llm_manager=lambda: FakeManager()
    ))
    project = config_manager.ProjectConfigManager(str(tmp_path / "project"))
    config = project.get_llm_config()
    assert config.api_key == "gemini-test-key"
    assert config.model_name == "gemini-3.8-flash"
