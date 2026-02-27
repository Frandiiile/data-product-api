def test_register_login_and_access(client):
    # Register
    r = client.post("/api/v1/auth/register", json={"email": "admin@mail.com", "password": "1234", "role": "admin"})
    assert r.status_code in (200, 201)

    # Login (OAuth2 form)
    r = client.post("/api/v1/auth/login", data={"username": "admin@mail.com", "password": "1234"})
    assert r.status_code == 200
    token = r.json()["access_token"]

    # Access protected endpoint
    r = client.get("/api/v1/datasets/prices?ticker=AAPL&start=2024-01-01&end=2024-01-02",
                   headers={"Authorization": f"Bearer {token}"})
    assert r.status_code == 200
    assert r.json()["ticker"] == "AAPL"