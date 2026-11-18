import pytest

import utils


@pytest.fixture(autouse=True)
def no_sleep(monkeypatch):
    """Testy nie mają czekać naprawdę."""
    monkeypatch.setattr(utils.time, "sleep", lambda s: None)


def test_retry_returns_value_when_first_call_works():
    calls = []

    @utils.retry(times=3)
    def ok():
        calls.append(1)
        return "done"

    assert ok() == "done"
    assert len(calls) == 1


def test_retry_succeeds_after_two_failures():
    calls = []

    @utils.retry(times=3)
    def flaky():
        calls.append(1)
        if len(calls) < 3:
            raise ConnectionError("network down")
        return "ok"

    assert flaky() == "ok"
    assert len(calls) == 3


def test_retry_raises_after_all_attempts():
    calls = []

    @utils.retry(times=3)
    def always_fails():
        calls.append(1)
        raise RuntimeError("boom")

    with pytest.raises(RuntimeError, match="boom"):
        always_fails()
    assert len(calls) == 3


def test_retry_ignores_exceptions_not_on_the_list():
    calls = []

    @utils.retry(times=3, exceptions=(KeyError,))
    def wrong_error():
        calls.append(1)
        raise ValueError("not retried")

    with pytest.raises(ValueError):
        wrong_error()
    assert len(calls) == 1


def test_retry_backoff_doubles_the_delay(monkeypatch):
    sleeps = []
    monkeypatch.setattr(utils.time, "sleep", lambda s: sleeps.append(s))

    @utils.retry(times=4, delay=1.0, backoff=2.0)
    def always_fails():
        raise RuntimeError("x")

    with pytest.raises(RuntimeError):
        always_fails()
    assert sleeps == [1.0, 2.0, 4.0]
