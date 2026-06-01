import pytest
from fastapi.testclient import TestClient
from main import app

@pytest.fixture
def client():
    return TestClient(app)

@pytest.fixture
def sample_customer():
    return {
        "CreditScore": 720,
        "Age": 35,
        "Balance": 25000,
        "Tenure": 3,
        "NumOfProducts": 2,
        "HasCrCard": 1,
        "IsActiveMember": 1,
        "EstimatedSalary": 75000,
        "Gender": "Male",
        "Country": "USA"
    }