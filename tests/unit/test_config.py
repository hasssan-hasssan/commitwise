import pytest

from commitwise.config.manager import ConfigError, ConfigManager
from commitwise.config.schema import default_config


def make_manager(tmp_path):
    config_dir = tmp_path / "commitwise"
    return ConfigManager(config_path=config_dir / "config.toml", config_dir=config_dir)


def test_load_creates_global_config_with_defaults(tmp_path):
    manager = make_manager(tmp_path)
    config = manager.load()
    assert config == default_config()
    assert manager.config_path.exists()


def test_load_without_create_is_read_only(tmp_path):
    manager = make_manager(tmp_path)
    assert manager.load(create=False) == default_config()
    assert not manager.config_path.exists()


def test_save_and_reload_config(tmp_path):
    manager = make_manager(tmp_path)
    config = default_config()
    config["local"]["model"] = "qwen2.5-coder"
    manager.save(config)
    assert manager.load()["local"]["model"] == "qwen2.5-coder"


def test_set_value_updates_config(tmp_path):
    manager = make_manager(tmp_path)
    manager.set_value("online.model", "openai/gpt-4.1")
    assert manager.load()["online"]["model"] == "openai/gpt-4.1"


def test_api_key_is_masked(tmp_path):
    manager = make_manager(tmp_path)
    config = default_config()
    config["online"]["api_key"] = "secret-token"
    manager.save(config)
    displayed = manager.get_masked_config()
    assert displayed["online"]["api_key"] == "********"
    assert manager.load()["online"]["api_key"] == "secret-token"


def test_unknown_setting_is_rejected(tmp_path):
    manager = make_manager(tmp_path)
    with pytest.raises(ConfigError):
        manager.set_value("online.unknown", "value")


def test_non_positive_diff_limit_is_rejected(tmp_path):
    manager = make_manager(tmp_path)
    with pytest.raises(ConfigError):
        manager.set_value("general.max_diff_size", 0)


def test_invalid_toml_is_reported(tmp_path):
    manager = make_manager(tmp_path)
    manager.config_dir.mkdir(parents=True)
    manager.config_path.write_text("[broken", encoding="utf-8")
    with pytest.raises(ConfigError):
        manager.load()
