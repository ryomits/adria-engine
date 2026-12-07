import logging

from adria_harness.main import MAKE_VOICE_TEXT, log_level


def test_a_new_voice_is_sampled_with_a_plain_polite_sentence():
    assert MAKE_VOICE_TEXT == ("こんにちは。今日はどんな一日でしたか。"
                               "気になることがあれば、何でも話してください。")


def test_info_by_default():
    assert log_level(verbose=False, quiet=False) == logging.INFO


def test_quiet_keeps_only_warnings():
    assert log_level(verbose=False, quiet=True) == logging.WARNING


def test_verbose_shows_debug():
    assert log_level(verbose=True, quiet=False) == logging.DEBUG
