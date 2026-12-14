from fastapi.testclient import TestClient
from app.main import app
from app.ml_service import ml_service

client = TestClient(app)

def test_login_and_dashboard():
    login = client.post('/api/auth/login', json={'email':'admin@cybertwin.ai','password':'admin123'})
    assert login.status_code == 200
    token = login.json()['access_token']
    response = client.get('/api/dashboard', headers={'Authorization': f'Bearer {token}'})
    assert response.status_code == 200
    assert response.json()['total_assets'] >= 1

def test_risk_assessment():
    login = client.post('/api/auth/login', json={'email':'admin@cybertwin.ai','password':'admin123'})
    token = login.json()['access_token']
    response = client.post('/api/risk/assess', headers={'Authorization': f'Bearer {token}'}, json={'asset_id':'AST-003','threat_likelihood':0.8,'impact':80})
    assert response.status_code == 200
    body = response.json()
    assert 0 <= body['risk_score'] <= 100
    assert body['risk_category'] in {'LOW','MEDIUM','HIGH','CRITICAL'}

def test_git_status_reports_repository_state():
    login = client.post('/api/auth/login', json={'email':'admin@cybertwin.ai','password':'admin123'})
    token = login.json()['access_token']
    response = client.get('/api/git/status', headers={'Authorization': f'Bearer {token}'})
    assert response.status_code == 200
    body = response.json()
    assert body['git_installed'] is True
    assert isinstance(body['changed_files'], list)

def test_health_and_deployment_status():
    health = client.get('/health')
    assert health.status_code == 200
    assert health.json()['status'] == 'healthy'

    login = client.post('/api/auth/login', json={'email':'admin@cybertwin.ai','password':'admin123'})
    token = login.json()['access_token']
    response = client.get('/api/deployment/status', headers={'Authorization': f'Bearer {token}'})
    assert response.status_code == 200
    body = response.json()
    assert body['github']['branch']
    assert body['render']['frontend']['status'] in {'not_configured', 'error', 'live', 'build_in_progress', 'build_failed', 'deployed'}

def test_missing_simulation_returns_structured_error():
    login = client.post('/api/auth/login', json={'email':'admin@cybertwin.ai','password':'admin123'})
    token = login.json()['access_token']
    response = client.get('/api/simulations/999999', headers={'Authorization': f'Bearer {token}'})
    assert response.status_code == 404
    assert response.json()['error']['message'] == 'Simulation not found'

def test_prediction():
    response = client.post('/api/predictions', json={'packet_count':4000,'bytes_transferred':5000000,'duration':20,'packet_rate':300,'failed_logins':25,'unique_connections':40,'protocol':'TCP','destination_port':22,'source_frequency':80,'asset_criticality':90,'vulnerability_score':80,'historical_incidents':5})
    assert response.status_code == 200
    assert response.json()['predicted_class'] in {'NORMAL','DDOS','BRUTE_FORCE','PORT_SCAN','DATA_TRANSFER','MALWARE','INSIDER','UNAUTHORIZED_ACCESS'}

def test_batch_prediction():
    payload={'packet_count':4000,'bytes_transferred':5000000,'duration':20,'packet_rate':300,'failed_logins':25,'unique_connections':40,'protocol':'TCP','destination_port':22,'source_frequency':80,'asset_criticality':90,'vulnerability_score':80,'historical_incidents':5}
    results = ml_service.predict_many([payload, payload])
    assert len(results) == 2
    assert all(result['predicted_class'] in {'NORMAL','DDOS','BRUTE_FORCE','PORT_SCAN','DATA_TRANSFER','MALWARE','INSIDER','UNAUTHORIZED_ACCESS'} for result in results)
