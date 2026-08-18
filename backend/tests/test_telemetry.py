import os
import uuid
import requests

BASE_URL = os.environ.get("REACT_APP_BACKEND_URL", "https://predictive-health-17.preview.emergentagent.com").rstrip("/")


def test_api_root():
    response = requests.get(f"{BASE_URL}/api/", timeout=15)
    assert response.status_code == 200
    assert "message" in response.json()


def test_get_telemetry_serialization():
    response = requests.get(f"{BASE_URL}/api/telemetry", timeout=15)
    assert response.status_code == 200
    data = response.json()
    assert isinstance(data, list)
    if data:
        assert "_id" not in data[0]
        for field in ("running_hours", "exhaust_temp", "lube_pressure", "vibration"):
            assert field in data[0]


def test_post_telemetry_and_verify_response():
    payload = {"source": "TEST_OPERATOR", "running_hours": 13001.0, "exhaust_temp": 410.5, "lube_pressure": 3.8, "vibration": 4.4, "note": f"TEST_{uuid.uuid4()}"}
    response = requests.post(f"{BASE_URL}/api/telemetry", json=payload, timeout=15)
    assert response.status_code == 200
    data = response.json()
    assert data["source"] == payload["source"]
    assert data["running_hours"] == payload["running_hours"]
    assert "id" in data and "timestamp" in data
    # Verify persistence via GET
    get_resp = requests.get(f"{BASE_URL}/api/telemetry", timeout=15)
    assert get_resp.status_code == 200
    ids = [item["id"] for item in get_resp.json()]
    assert data["id"] in ids