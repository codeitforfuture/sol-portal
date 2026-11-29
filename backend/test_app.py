import pytest
from app import create_app
from extensions import db
from models import UserAccount

# This creates a fake, temporary database just for testing
@pytest.fixture
def app():
    app = create_app("testing")
    with app.app_context():
        db.create_all()
        # Create a dummy user to test the login
        u = UserAccount(full_name="Test TIC", email="test@tic.com", role="TIC", is_active=True)
        u.set_password("password")
        db.session.add(u)
        db.session.commit()
        yield app
        db.drop_all() # Delete the fake database after tests finish

@pytest.fixture
def client(app):
    return app.test_client()

# TEST 1: Can a user log in with correct credentials?
def test_login_success(client):
    res = client.post('/api/auth/login', json={"email": "test@tic.com", "password": "password"})
    assert res.status_code == 200
    assert 'access_token' in res.json

# TEST 2: Does the system block a wrong password?
def test_login_fail(client):
    res = client.post('/api/auth/login', json={"email": "test@tic.com", "password": "wrong_password"})
    assert res.status_code == 401

# TEST 3: Are the APIs protected? 
def test_role_protection(client):
    # 1. Try to access the admin dashboard WITHOUT logging in (Should Fail)
    res = client.get('/api/admin/dashboard')
    assert res.status_code == 401
    
    # 2. Log in to get the secret token
    res = client.post('/api/auth/login', json={"email": "test@tic.com", "password": "password"})
    token = res.json['access_token']
    
    # 3. Try to access the admin dashboard WITH the token (Should Pass)
    res = client.get('/api/admin/dashboard', headers={"Authorization": f"Bearer {token}"})
    assert res.status_code == 200