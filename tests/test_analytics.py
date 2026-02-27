def test_returns_endpoint(client):
    client.post("/api/v1/auth/register", json={"email": "u@mail.com", "password": "1234", "role": "viewer"})
    r = client.post("/api/v1/auth/login", data={"username": "u@mail.com", "password": "1234"})
    token = r.json()["access_token"]

    r = client.get("/api/v1/datasets/prices/returns?ticker=AAPL&start=2024-01-01&end=2024-01-02",
                   headers={"Authorization": f"Bearer {token}"})
    assert r.status_code == 200
    data = r.json()["data"]
    assert len(data) >= 2
    # second day should have pct_change
    assert data[1]["pct_change"] is not None