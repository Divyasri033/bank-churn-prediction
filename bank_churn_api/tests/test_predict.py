def test_predict_guest(client, sample_customer):
    response = client.post("/predict", json=sample_customer)
    assert response.status_code == 200
    data = response.json()
    assert "churn_probability" in data
    assert 0 <= data["churn_probability"] <= 1

def test_explain_returns_top_factors(client, sample_customer):
    response = client.post("/explain", json=sample_customer)
    assert response.status_code == 200
    data = response.json()
    assert "top_factors" in data
    assert isinstance(data["top_factors"], list)