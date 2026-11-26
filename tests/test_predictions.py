from conftest import login


def test_prediction_api_requires_authentication(client):
    response = client.post('/api/predictions', json={'student_id': 'TEST-1001', 'features': {}})
    assert response.status_code == 401


def test_prediction_contract_is_available(client):
    login(client)
    response = client.get('/api/predictions/contract')
    assert response.status_code == 200
    data = response.get_json()['data']
    assert len(data['feature_columns']) == 30


def test_prediction_rejects_missing_features(client):
    login(client)
    response = client.post('/api/predictions', json={'student_id': 'TEST-1001', 'features': {}})
    assert response.status_code == 422
