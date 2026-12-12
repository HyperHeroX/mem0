"""Tests for server/server_state.py config merging.

Switching the LLM or embedder provider must replace that section's config
instead of deep-merging it, otherwise provider-specific keys from the old
provider (e.g. ``openai_base_url``) leak into the new provider's config class
and ``Memory.from_config`` raises on the unexpected keyword argument.
"""

import importlib
import sys
from pathlib import Path
from unittest.mock import patch

import pytest

SERVER_DIR = Path(__file__).resolve().parent.parent / "server"


@pytest.fixture
def server_state():
    sys.path.insert(0, str(SERVER_DIR))
    try:
        module = importlib.import_module("server_state")
        module = importlib.reload(module)
        with patch.object(module, "Memory") as memory_cls, patch.object(module, "_save_overrides"), patch.object(
            module, "_load_overrides", return_value={}
        ):
            memory_cls.from_config.side_effect = lambda cfg: cfg
            yield module
    finally:
        sys.path.remove(str(SERVER_DIR))


BASE = {
    "llm": {"provider": "openai", "config": {"api_key": "env-key", "model": "gpt-5-mini", "temperature": 0.2}},
    "embedder": {"provider": "openai", "config": {"api_key": "env-key", "model": "text-embedding-3-small"}},
}


def test_same_provider_update_deep_merges(server_state):
    server_state.initialize_state(BASE)
    result = server_state.update_config(
        {"llm": {"provider": "openai", "config": {"model": "gemma4", "openai_base_url": "http://ollama:11434/v1"}}}
    )
    assert result["llm"]["config"] == {
        "api_key": "env-key",
        "model": "gemma4",
        "temperature": 0.2,
        "openai_base_url": "http://ollama:11434/v1",
    }


def test_provider_switch_replaces_section_config(server_state):
    server_state.initialize_state(BASE)
    server_state.update_config({"llm": {"provider": "openai", "config": {"openai_base_url": "http://x/v1"}}})
    result = server_state.update_config({"llm": {"provider": "anthropic", "config": {"model": "claude-sonnet-5-5"}}})
    assert result["llm"] == {"provider": "anthropic", "config": {"model": "claude-sonnet-5-5"}}
    # The untouched embedder section is still deep-merged as before.
    assert result["embedder"] == BASE["embedder"]


def test_provider_switch_replaces_persisted_overrides(server_state):
    server_state.initialize_state(BASE)
    server_state._load_overrides.return_value = {
        "llm": {"provider": "openai", "config": {"openai_base_url": "http://x/v1"}}
    }
    server_state.update_config({"llm": {"provider": "anthropic", "config": {"model": "claude-sonnet-5-5"}}})
    saved = server_state._save_overrides.call_args.args[0]
    assert saved["llm"] == {"provider": "anthropic", "config": {"model": "claude-sonnet-5-5"}}
