"""
Tests for ML Progress endpoints.
"""

import pytest
from fastapi.testclient import TestClient
from uuid import uuid4


@pytest.fixture
def client():
    """Create test client."""
    from app.main import app
    return TestClient(app)


def test_model_card_endpoint(client):
    """Test GET /ml/model-card endpoint."""
    response = client.get("/ml/model-card")
    
    # Should return 200 or 503 (if model artifacts missing)
    assert response.status_code in [200, 503]
    
    if response.status_code == 200:
        data = response.json()
        assert "framework" in data
        assert "version" in data
        assert "features" in data


def test_progress_endpoint_missing_player(client):
    """Test GET /ml/progress with invalid player ID."""
    fake_id = str(uuid4())
    response = client.get(f"/ml/progress?playerId={fake_id}&windows=30,60,90")
    
    # Should return 404 for non-existent player
    assert response.status_code == 404


def test_progress_endpoint_invalid_format(client):
    """Test GET /ml/progress with invalid player ID format."""
    response = client.get("/ml/progress?playerId=invalid&windows=30,60,90")
    
    # Should return 422 for invalid UUID format
    assert response.status_code == 422


def test_progress_endpoint_invalid_windows(client):
    """Test GET /ml/progress with invalid window values."""
    fake_id = str(uuid4())
    response = client.get(f"/ml/progress?playerId={fake_id}&windows=invalid,60,90")
    
    # Should return 422 for invalid window format
    assert response.status_code == 422


def test_predict_endpoint_missing_player(client):
    """Test GET /ml/predict with invalid player ID."""
    fake_id = str(uuid4())
    response = client.get(f"/ml/predict?playerId={fake_id}")
    
    # Should return 404 for non-existent player
    assert response.status_code == 404


def test_predict_endpoint_invalid_format(client):
    """Test GET /ml/predict with invalid player ID format."""
    response = client.get("/ml/predict?playerId=invalid")
    
    # Should return 422 for invalid UUID format
    assert response.status_code == 422


@pytest.mark.skip(reason="Requires seeded data")
def test_progress_endpoint_with_real_player(client):
    """Test GET /ml/progress with real player ID (requires seeded data)."""
    # This test requires a real player ID from seeded data
    # player_id = "..."  # Get from seed_demo_data.py output
    # response = client.get(f"/ml/progress?playerId={player_id}&windows=30,60,90")
    # assert response.status_code == 200
    # data = response.json()
    # assert "player_id" in data
    # assert "windows" in data
    # assert "30" in data["windows"]
    # assert "60" in data["windows"]
    # assert "90" in data["windows"]
    pass


@pytest.mark.skip(reason="Requires seeded data")
def test_predict_endpoint_with_real_player(client):
    """Test GET /ml/predict with real player ID (requires seeded data)."""
    # This test requires a real player ID from seeded data
    # player_id = "..."  # Get from seed_demo_data.py output
    # response = client.get(f"/ml/predict?playerId={player_id}")
    # assert response.status_code == 200
    # data = response.json()
    # assert "player_id" in data
    # assert "progress_score_30d" in data
    # assert "progress_score_60d" in data
    # assert "progress_score_90d" in data
    pass

