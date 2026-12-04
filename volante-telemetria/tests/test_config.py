import json

from volante_telemetria.config import Config, app_data_dir, default_config


def test_defaults():
    data = default_config()
    assert data["http_port"] == 8766
    assert data["https_port"] == 8767
    assert data["controller"]["backend"] == "auto"
    assert data["ui"]["show_latency"] is True


def test_update_merges_nested_dicts():
    config = Config()
    config.update({"controller": {"deadzone": 0.2}})
    assert config.get("controller.deadzone") == 0.2
    assert config.get("controller.backend") == "auto"
    assert config.get("http_port") == 8766


def test_update_rejects_invalid_patch_atomically():
    config = Config()
    original = config.public()
    try:
        config.update({"http_port": 0})
    except ValueError:
        pass
    else:
        raise AssertionError("Se esperaba ValueError")
    assert config.public() == original


def test_validate_clamps_values():
    config = Config()
    config.data["controller"].update(
        {
            "deadzone": 9,
            "trigger_deadzone": -1,
            "steer_curve": 0,
            "smoothing": 5,
            "backend": "raro",
        }
    )
    config.validate()
    controller = config.data["controller"]
    assert controller["deadzone"] == 0.5
    assert controller["trigger_deadzone"] == 0.0
    assert controller["steer_curve"] == 0.25
    assert controller["smoothing"] == 0.95
    assert controller["backend"] == "auto"


def test_save_and_load(tmp_path):
    path = tmp_path / "config.json"
    config = Config(path)
    config.update({"http_port": 9000, "ui": {"haptics": False}})
    config.save()
    assert json.loads(path.read_text(encoding="utf-8"))["http_port"] == 9000
    loaded = Config(path)
    assert loaded.get("http_port") == 9000
    assert loaded.get("ui.haptics") is False
    assert loaded.get("ui.show_latency") is True


def test_broken_config_falls_back_to_defaults(tmp_path):
    path = tmp_path / "config.json"
    path.write_text("{ esto no es json", encoding="utf-8")
    config = Config(path)
    assert config.public() == default_config()


def test_reset_restores_defaults(tmp_path):
    config = Config(tmp_path / "config.json")
    config.update({"http_port": 9999})
    config.reset()
    assert config.get("http_port") == 8766


def test_app_data_dir_override(tmp_path, monkeypatch):
    monkeypatch.setenv("VOLANTE_DATA_DIR", str(tmp_path / "data"))
    result = app_data_dir()
    assert result == tmp_path / "data"
    assert result.is_dir()
