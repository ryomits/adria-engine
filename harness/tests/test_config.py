import pytest

from adria_harness.config import ConfigError, load_config


def home(tmp_path, toml=""):
    (tmp_path / "config.toml").write_text(toml, encoding="utf-8")
    return load_config(tmp_path)


def test_the_persona_lives_in_the_home(tmp_path):
    assert home(tmp_path).persona_path == tmp_path / "persona.md"


def test_memory_lives_in_the_home(tmp_path):
    assert home(tmp_path).memory_path == tmp_path / "memory" / "summary.md"


def test_transcripts_live_in_the_home(tmp_path):
    assert home(tmp_path).transcript_dir == tmp_path / "conversation-logs"


def test_transcripts_are_kept_for_seven_days_by_default(tmp_path):
    assert home(tmp_path).memory.transcript_retention_days == 7


def test_idle_timeout_defaults_to_five_minutes(tmp_path):
    assert home(tmp_path).conversation.idle_timeout_sec == 300


def test_idle_timeout_is_set_in_minutes(tmp_path):
    cfg = home(tmp_path, "[conversation]\nidle_timeout_min = 1.5\n")
    assert cfg.conversation.idle_timeout_sec == 90


def test_non_positive_idle_timeout_is_rejected(tmp_path):
    with pytest.raises(ConfigError):
        home(tmp_path, "[conversation]\nidle_timeout_min = 0\n")


def test_unknown_setting_is_rejected(tmp_path):
    with pytest.raises(ConfigError):
        home(tmp_path, "[memory]\nmax_char = 10\n")


def test_misspelled_section_is_rejected(tmp_path):
    with pytest.raises(ConfigError, match="stts"):
        home(tmp_path, "[stts]\n")


def test_unknown_general_key_is_rejected(tmp_path):
    with pytest.raises(ConfigError, match="filler"):
        home(tmp_path, '[general]\nfiller = ["えっと。"]\n')


def test_default_model_is_qwen3_8(tmp_path):
    assert home(tmp_path).llm.model == "qwen3.8:latest"


def test_default_fillers_are_plain_hesitations(tmp_path):
    assert home(tmp_path).fillers == ["えっと。", "少々お待ちください。"]


def test_thinking_is_off_by_default(tmp_path):
    cfg = home(tmp_path)
    assert cfg.llm.think is False
    assert cfg.llm.summary_think is False


def test_thinking_is_set_for_replies_and_summaries_separately(tmp_path):
    cfg = home(tmp_path, '[llm]\nthink = true\nsummary_think = "low"\n')
    assert cfg.llm.think is True
    assert cfg.llm.summary_think == "low"


@pytest.mark.parametrize("value", ['"yes"', '"true"', "1"])
def test_an_unknown_thinking_value_is_rejected(tmp_path, value):
    with pytest.raises(ConfigError, match="llm.think"):
        home(tmp_path, f"[llm]\nthink = {value}\n")


def test_fillers_are_read(tmp_path):
    assert home(tmp_path, '[general]\nfillers = ["えっと。"]\n').fillers == ["えっと。"]
