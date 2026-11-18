import pandas as pd
import pytest
import requests

import ingest_macro as im
import utils


@pytest.fixture(autouse=True)
def no_sleep(monkeypatch):
    monkeypatch.setattr(utils.time, "sleep", lambda s: None)


class FakeResponse:
    def __init__(self, payload, status_ok=True):
        self._payload = payload
        self._ok = status_ok

    def raise_for_status(self):
        if not self._ok:
            raise requests.HTTPError("500 for url: ...api_key=SECRET")

    def json(self):
        return self._payload


def test_fred_gaps_marked_with_dot_are_dropped(monkeypatch):
    payload = {
        "observations": [
            {"date": "2024-01-02", "value": "4.0"},
            {"date": "2024-01-03", "value": "."},  # NaN by FRED
            {"date": "2024-01-04", "value": "4.2"},
        ]
    }
    monkeypatch.setattr(im.requests, "get", lambda *a, **k: FakeResponse(payload))

    df = im.fetch_series("DGS10", start="2024-01-01")

    assert list(df.columns) == ["indicator_code", "obs_date", "value"]
    assert len(df) == 2
    assert (df["indicator_code"] == "DGS10").all()
    assert df["value"].tolist() == [4.0, 4.2]


def test_empty_response_gives_empty_frame_with_columns(monkeypatch):
    monkeypatch.setattr(
        im.requests, "get", lambda *a, **k: FakeResponse({"observations": []})
    )

    df = im.fetch_series("VIXCLS", start="2024-01-01")

    assert df.empty
    assert list(df.columns) == ["indicator_code", "obs_date", "value"]


def test_obs_date_is_python_date_not_string(monkeypatch):
    payload = {"observations": [{"date": "2024-01-02", "value": "1.5"}]}
    monkeypatch.setattr(im.requests, "get", lambda *a, **k: FakeResponse(payload))

    df = im.fetch_series("DTWEXBGS", start="2024-01-01")

    assert df["obs_date"].iloc[0] == pd.Timestamp("2024-01-02").date()


def test_api_key_is_not_leaked_in_error_message(monkeypatch):
    def boom(*a, **k):
        raise requests.ConnectionError("failed: https://x?api_key=SECRET")

    monkeypatch.setattr(im.requests, "get", boom)

    with pytest.raises(requests.RequestException) as exc:
        im.fetch_series("DGS10", start="2024-01-01")

    assert "SECRET" not in str(exc.value)
    assert "api_key" not in str(exc.value)


def test_http_error_is_retried_three_times(monkeypatch):
    calls = []

    def bad(*a, **k):
        calls.append(1)
        return FakeResponse({}, status_ok=False)

    monkeypatch.setattr(im.requests, "get", bad)

    with pytest.raises(requests.RequestException):
        im.fetch_series("DGS10", start="2024-01-01")

    assert len(calls) == 3
