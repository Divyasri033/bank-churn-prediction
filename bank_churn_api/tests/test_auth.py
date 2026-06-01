def test_public_endpoints(client):
    # Home should be accessible without auth
    response = client.get("/")
    assert response.status_code == 200

def test_signup_missing_password(client):
    response = client.post("/auth/signup", json={"email": "test@example.com"})
    assert response.status_code == 422  # validation error