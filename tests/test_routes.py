from conftest import login


def test_app_redirects_home_to_dashboard(client):
    response = client.get('/')
    assert response.status_code == 302
    assert response.headers['Location'].endswith('/dashboard')


def test_dashboard_requires_login(client):
    response = client.get('/dashboard')
    assert response.status_code == 302
    assert response.headers['Location'].startswith('/login')


def test_api_requires_login(client):
    dashboard = client.get('/api/dashboard')
    students = client.get('/api/students')
    assert dashboard.status_code == 401
    assert students.status_code == 401


def test_dashboard_and_student_data_render_after_login(client):
    login(client)
    dashboard = client.get('/dashboard')
    students = client.get('/api/students')
    assert dashboard.status_code == 200
    assert b'Student Dropout EWS' in dashboard.data
    assert students.status_code == 200
    assert students.get_json()['data'][0]['student_number'] == 'TEST-1001'


def test_advisor_cannot_create_student(client):
    login(client, email="advisor@example.test")
    response = client.post('/api/students', json={
        'student_number': 'TEST-2002', 'name': 'New Student',
        'programme': 'Computing', 'study_year': 1,
    })
    assert response.status_code == 403


def test_registrar_can_create_student(client):
    login(client, email="registrar@example.test")
    response = client.post('/api/students', json={
        'student_number': 'TEST-2002', 'name': 'New Student',
        'programme': 'Computing', 'study_year': 1,
    })
    assert response.status_code == 201
