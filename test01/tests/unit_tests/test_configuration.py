import pytest

from agent.configuration import ConfigurationError, Settings


def set_required_environment(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("DASHSCOPE_API_KEY", "qwen-key")
    monkeypatch.setenv("RAGFLOW_BASE_URL", "https://ragflow.example/")
    monkeypatch.setenv("RAGFLOW_API_KEY", "ragflow-key")


def test_settings_requires_allowed_datasets(monkeypatch: pytest.MonkeyPatch) -> None:
    set_required_environment(monkeypatch)
    monkeypatch.delenv("RAGFLOW_ALLOWED_DATASET_IDS", raising=False)

    with pytest.raises(ConfigurationError, match="RAGFLOW_ALLOWED_DATASET_IDS"):
        Settings.from_env()


def test_settings_normalizes_values(monkeypatch: pytest.MonkeyPatch) -> None:
    set_required_environment(monkeypatch)
    monkeypatch.setenv("RAGFLOW_ALLOWED_DATASET_IDS", "beta, alpha, beta")

    settings = Settings.from_env()

    assert settings.ragflow_base_url == "https://ragflow.example"
    assert settings.allowed_dataset_ids == ("beta", "alpha")
    assert settings.qwen_model == "qwen-plus"
    assert settings.ragflow_timeout_seconds == 30.0


def test_settings_rejects_non_positive_timeout(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    set_required_environment(monkeypatch)
    monkeypatch.setenv("RAGFLOW_ALLOWED_DATASET_IDS", "alpha")
    monkeypatch.setenv("RAGFLOW_TIMEOUT_SECONDS", "0")

    with pytest.raises(ConfigurationError, match="RAGFLOW_TIMEOUT_SECONDS"):
        Settings.from_env()
