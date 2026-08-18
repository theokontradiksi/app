"""Tests for maintenance schedule endpoints (new feature: Jadwal Maintenance Otomatis)."""
import os
import pytest
import requests

BASE_URL = os.environ.get("REACT_APP_BACKEND_URL", "https://predictive-health-17.preview.emergentagent.com").rstrip("/")
API = f"{BASE_URL}/api"


@pytest.fixture(scope="module")
def client():
    s = requests.Session()
    s.headers.update({"Content-Type": "application/json"})
    return s


@pytest.fixture(autouse=True)
def _cleanup(client):
    # ensure predictable starting state: reset all done flags to False
    yield
    # after each test, uncheck all tasks so DB ends in an all-unchecked state
    try:
        tasks = client.get(f"{API}/maintenance/schedule").json()
        for t in tasks:
            if t.get("done"):
                client.post(f"{API}/maintenance/schedule/{t['parameter']}/toggle", json={"done": False})
    except Exception:
        pass


def _sync_all(client, hours=1200):
    payload = {"tasks": [
        {"parameter": "exhaust_temp", "due_date": "2026-02-01", "hours_left": hours},
        {"parameter": "lube_pressure", "due_date": "2026-02-05", "hours_left": hours + 100},
        {"parameter": "vibration", "due_date": "2026-02-10", "hours_left": hours + 200},
    ]}
    return client.post(f"{API}/maintenance/schedule/sync", json=payload)


class TestScheduleSync:
    def test_sync_upserts_and_returns_list(self, client):
        r = _sync_all(client)
        assert r.status_code == 200
        data = r.json()
        params = {d["parameter"] for d in data}
        assert {"exhaust_temp", "lube_pressure", "vibration"}.issubset(params)
        # sorted by due_date
        dates = [d["due_date"] for d in data]
        assert dates == sorted(dates)

    def test_sync_unknown_parameter_400(self, client):
        r = client.post(f"{API}/maintenance/schedule/sync", json={"tasks": [
            {"parameter": "bogus_param", "due_date": "2026-02-01", "hours_left": 100}
        ]})
        assert r.status_code == 400

    def test_resync_updates_only_not_done(self, client):
        _sync_all(client, hours=1000)
        # mark exhaust_temp done
        tog = client.post(f"{API}/maintenance/schedule/exhaust_temp/toggle", json={"done": True})
        assert tog.status_code == 200
        done_task = tog.json()
        assert done_task["done"] is True
        assert done_task["completed_at"] != ""
        prev_due = done_task["due_date"]
        prev_hours = done_task["hours_left"]

        # re-sync with different values
        r = client.post(f"{API}/maintenance/schedule/sync", json={"tasks": [
            {"parameter": "exhaust_temp", "due_date": "2027-01-01", "hours_left": 9999},
            {"parameter": "lube_pressure", "due_date": "2027-01-02", "hours_left": 8888},
        ]})
        assert r.status_code == 200
        data = {d["parameter"]: d for d in r.json()}
        # done task must keep its values + done flag
        assert data["exhaust_temp"]["done"] is True
        assert data["exhaust_temp"]["due_date"] == prev_due
        assert data["exhaust_temp"]["hours_left"] == prev_hours
        # not-done task must be updated
        assert data["lube_pressure"]["due_date"] == "2027-01-02"
        assert data["lube_pressure"]["hours_left"] == 8888
        assert data["lube_pressure"]["done"] is False


class TestScheduleGet:
    def test_get_returns_sorted_by_due_date(self, client):
        _sync_all(client)
        r = client.get(f"{API}/maintenance/schedule")
        assert r.status_code == 200
        dates = [d["due_date"] for d in r.json()]
        assert dates == sorted(dates)


class TestScheduleToggle:
    def test_toggle_done_and_clear(self, client):
        _sync_all(client)
        # set done
        r1 = client.post(f"{API}/maintenance/schedule/vibration/toggle", json={"done": True})
        assert r1.status_code == 200
        assert r1.json()["done"] is True
        assert r1.json()["completed_at"] != ""
        # GET verify persistence
        tasks = {t["parameter"]: t for t in client.get(f"{API}/maintenance/schedule").json()}
        assert tasks["vibration"]["done"] is True

        # clear done
        r2 = client.post(f"{API}/maintenance/schedule/vibration/toggle", json={"done": False})
        assert r2.status_code == 200
        assert r2.json()["done"] is False
        assert r2.json()["completed_at"] == ""

    def test_toggle_unknown_parameter_404(self, client):
        r = client.post(f"{API}/maintenance/schedule/bogus/toggle", json={"done": True})
        assert r.status_code == 404
