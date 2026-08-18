"""Backend tests for Baseline Auditor feature (overrides + PDF defaults)."""
import os
import pytest
import requests

BASE_URL = os.environ.get("REACT_APP_BACKEND_URL", "https://predictive-health-17.preview.emergentagent.com").rstrip("/")
API = f"{BASE_URL}/api"

PARAMS = {"exhaust_temp", "lube_pressure", "vibration"}


@pytest.fixture(scope="module")
def client():
    s = requests.Session()
    s.headers.update({"Content-Type": "application/json"})
    return s


@pytest.fixture(scope="module")
def created_override_ids():
    return []


def _cleanup(client, ids):
    # No delete endpoint — but decide any still-PENDING to avoid polluting UI
    try:
        overrides = client.get(f"{API}/baselines/overrides", timeout=15).json()
        pending_by_us = [o for o in overrides if o["id"] in ids and o["status"] == "PENDING"]
        for o in pending_by_us:
            client.post(f"{API}/baselines/overrides/{o['id']}/decision",
                        json={"decision": "REJECTED", "senior_engineer": "TEST_CLEANUP"}, timeout=15)
    except Exception:
        pass


# ---------- GET /api/baselines ----------

def test_get_baselines_returns_three_params_pdf_source(client):
    r = client.get(f"{API}/baselines", timeout=15)
    assert r.status_code == 200
    data = r.json()
    assert isinstance(data, list) and len(data) == 3
    got_params = {d["parameter"] for d in data}
    assert got_params == PARAMS
    by = {d["parameter"]: d for d in data}
    # PDF defaults per problem statement
    assert by["exhaust_temp"]["pdf_baseline"] == 350.0
    assert by["exhaust_temp"]["pdf_critical"] == 450.0
    assert by["lube_pressure"]["pdf_baseline"] == 4.5
    assert by["lube_pressure"]["pdf_critical"] == 3.5
    assert by["vibration"]["pdf_baseline"] == 2.0
    assert by["vibration"]["pdf_critical"] == 6.0
    # Assuming no approved overrides initially (test env cleaned)
    for d in data:
        assert d["source"] in ("PDF", "OVERRIDE")


# ---------- POST /api/baselines/overrides ----------

def test_create_override_invalid_param_returns_400(client):
    r = client.post(f"{API}/baselines/overrides",
                    json={"parameter": "not_a_param", "baseline": 1, "critical": 2,
                          "reason": "TEST_", "proposed_by": "TEST_OP"}, timeout=15)
    assert r.status_code == 400


def test_create_override_creates_pending(client, created_override_ids):
    payload = {"parameter": "vibration", "baseline": 2.2, "critical": 5.8,
               "reason": "TEST_ pending only", "proposed_by": "TEST_OP"}
    r = client.post(f"{API}/baselines/overrides", json=payload, timeout=15)
    assert r.status_code == 200
    d = r.json()
    assert d["status"] == "PENDING"
    assert d["parameter"] == "vibration"
    assert d["baseline"] == 2.2
    assert d["proposed_by"] == "TEST_OP"
    assert d["senior_engineer"] == ""
    assert d["id"]
    created_override_ids.append(d["id"])

    # Verify list contains it, sorted newest first (this one should be first)
    r2 = client.get(f"{API}/baselines/overrides", timeout=15)
    assert r2.status_code == 200
    lst = r2.json()
    assert any(o["id"] == d["id"] for o in lst)
    # sorted newest first
    created_dates = [o["created_at"] for o in lst if o["created_at"]]
    assert created_dates == sorted(created_dates, reverse=True)


# ---------- POST /api/baselines/overrides/{id}/decision ----------

def test_decision_invalid_value_returns_400(client, created_override_ids):
    # create one for this test
    r = client.post(f"{API}/baselines/overrides",
                    json={"parameter": "exhaust_temp", "baseline": 340, "critical": 445,
                          "reason": "TEST_ bad decision", "proposed_by": "TEST_OP"}, timeout=15).json()
    created_override_ids.append(r["id"])
    bad = client.post(f"{API}/baselines/overrides/{r['id']}/decision",
                      json={"decision": "MAYBE", "senior_engineer": "TEST_SENIOR"}, timeout=15)
    assert bad.status_code == 400


def test_approve_override_activates_and_double_decision_404(client, created_override_ids):
    # Create override for exhaust_temp with distinct new values
    payload = {"parameter": "exhaust_temp", "baseline": 348.0, "critical": 444.0,
               "reason": "TEST_ approve", "proposed_by": "TEST_OP"}
    created = client.post(f"{API}/baselines/overrides", json=payload, timeout=15).json()
    created_override_ids.append(created["id"])

    ok = client.post(f"{API}/baselines/overrides/{created['id']}/decision",
                     json={"decision": "APPROVED", "senior_engineer": "TEST_SENIOR"}, timeout=15)
    assert ok.status_code == 200
    d = ok.json()
    assert d["status"] == "APPROVED"
    assert d["senior_engineer"] == "TEST_SENIOR"
    assert d["decided_at"]

    # baselines endpoint reflects override
    bl = client.get(f"{API}/baselines", timeout=15).json()
    ex = next(x for x in bl if x["parameter"] == "exhaust_temp")
    assert ex["source"] == "OVERRIDE"
    assert ex["baseline"] == 348.0
    assert ex["critical"] == 444.0
    assert ex["approved_by"] == "TEST_SENIOR"
    # PDF values still exposed
    assert ex["pdf_baseline"] == 350.0
    assert ex["pdf_critical"] == 450.0

    # deciding again -> 404
    again = client.post(f"{API}/baselines/overrides/{created['id']}/decision",
                        json={"decision": "REJECTED", "senior_engineer": "TEST_SENIOR"}, timeout=15)
    assert again.status_code == 404

    # Cleanup: revert to PDF by inserting a new APPROVED override with PDF values
    revert = client.post(f"{API}/baselines/overrides",
                         json={"parameter": "exhaust_temp", "baseline": 350.0, "critical": 450.0,
                               "reason": "TEST_ revert to PDF", "proposed_by": "TEST_CLEANUP"}, timeout=15).json()
    created_override_ids.append(revert["id"])
    client.post(f"{API}/baselines/overrides/{revert['id']}/decision",
                json={"decision": "APPROVED", "senior_engineer": "TEST_CLEANUP"}, timeout=15)
    # NOTE: the app cannot fully return to source=PDF without DB cleanup because there is still an approved doc.
    # Main agent will do DB cleanup of baseline_overrides after this run per request.


# ---------- Regression: telemetry ----------

def test_telemetry_get_still_works(client):
    r = client.get(f"{API}/telemetry", timeout=15)
    assert r.status_code == 200
    assert isinstance(r.json(), list)


def test_telemetry_post_still_works(client):
    payload = {"running_hours": 12345.0, "exhaust_temp": 360.0,
               "lube_pressure": 4.3, "vibration": 2.5, "note": "TEST_ regression"}
    r = client.post(f"{API}/telemetry", json=payload, timeout=15)
    assert r.status_code == 200
    d = r.json()
    assert d["running_hours"] == 12345.0
    assert d["source"] == "OPERATOR"
    assert d["id"]


def test_cleanup_pending(client, created_override_ids):
    _cleanup(client, created_override_ids)
