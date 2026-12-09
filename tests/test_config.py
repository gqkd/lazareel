import pytest

from lazareel.config import DEFAULTS, load_config


def _load(tmp_path, vision_yaml):
    path = tmp_path / "config.yaml"
    path.write_text(f"vault:\n  repo: someone/vault\nvision:\n{vision_yaml}")
    return load_config(path)


def test_default_chain(tmp_path):
    cfg = _load(tmp_path, "  max_frames: 6\n")
    assert cfg.gemini_models == tuple(DEFAULTS["vision"]["gemini_models"])


def test_old_single_model_key_still_works(tmp_path):
    assert _load(tmp_path, "  gemini_model: gemini-x\n").gemini_models == ("gemini-x",)


def test_list_replaces_the_default_and_a_string_is_one_model(tmp_path):
    assert _load(tmp_path, "  gemini_models: [a, b]\n").gemini_models == ("a", "b")
    assert _load(tmp_path, "  gemini_models: a\n").gemini_models == ("a",)


def test_empty_chain_is_refused(tmp_path):
    with pytest.raises(SystemExit):
        _load(tmp_path, "  gemini_models: []\n")


def test_a_label_can_have_its_own_report_model(tmp_path):
    from lazareel.report import report_model

    path = tmp_path / "config.yaml"
    path.write_text(
        "vault:\n  repo: someone/vault\nreport:\n  model: sonnet\nlabels:\n  default: altro\n  items:\n"
        "    azienda:\n      model: opus\n    altro: {}\n"
    )
    cfg = load_config(path)
    assert cfg.labels["azienda"].model == "opus" and cfg.labels["altro"].model is None
    assert report_model(cfg, "azienda") == "opus"
    assert report_model(cfg, "altro") == "sonnet"
    assert report_model(cfg, "removed-label") == "sonnet"  # a stored label no longer in the config


def test_panel_port(tmp_path):
    assert _load(tmp_path, "  max_frames: 6\n").panel_port == 8642
    path = tmp_path / "config.yaml"
    path.write_text("vault:\n  repo: someone/vault\npanel:\n  port: 9100\n")
    assert load_config(path).panel_port == 9100
    for bad in ("80", "70000", "abc"):
        path.write_text(f"vault:\n  repo: someone/vault\npanel:\n  port: {bad}\n")
        with pytest.raises(SystemExit):
            load_config(path)
