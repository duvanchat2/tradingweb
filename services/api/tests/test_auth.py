import secrets
from app.models.schema import User,Office
from app.routers.auth import current_registration_code
from app.core.config import Settings
import pytest

def credentials():
    return {'email':'new@example.com','password':secrets.token_urlsafe(20)}

@pytest.fixture
def registration_code(db):
    office=Office(name='Registration Test Office',token_secret='e'*64)
    db.add(office);db.commit()
    return current_registration_code(office)

def test_registration_login_rotation_logout(client,db):
    body = credentials()
    office=Office(name='Bogotá',token_secret='a'*64);db.add(office);db.commit()
    office_code=current_registration_code(office)
    response = client.post('/api/auth/register',json={**body,'full_name':'Demo','role':'superworker',
        'country':'CO','phone':'+573001112233','registration_code':office_code})
    assert response.status_code == 201
    assert response.json()['role'] == 'client'
    assert 'password_hash' not in response.json()
    assert response.json()['country'] == 'CO'
    assert response.json()['phone'] == '+573001112233'
    assert response.json()['registration_code'] == office_code
    assert client.post('/api/auth/register',json={**body,'full_name':'Demo','registration_code':office_code}).status_code == 409
    assert client.post('/api/auth/login',json={**body,'password':secrets.token_urlsafe(24)}).status_code == 401
    response = client.post('/api/auth/login',json=body)
    assert response.status_code == 200
    pair = response.json()
    headers = {'Authorization':'Bearer '+pair['access_token']}
    assert client.get('/api/auth/me',headers=headers).json()['email'] == body['email']
    assert client.get('/api/auth/me',headers={'Authorization':'Bearer '+pair['refresh_token']}).status_code == 401
    rotated = client.post('/api/auth/refresh',json={'refresh_token':pair['refresh_token']})
    assert rotated.status_code == 200
    headers = {'Authorization':'Bearer '+rotated.json()['access_token']}
    assert client.post('/api/auth/logout',headers=headers).status_code == 204
    assert client.get('/api/auth/me',headers=headers).status_code == 401
    assert client.post('/api/auth/refresh',json={'refresh_token':rotated.json()['refresh_token']}).status_code == 401

def test_refresh_replay_revokes_session(client,registration_code):
    body = credentials()
    client.post('/api/auth/register',json={**body,'full_name':'Demo','registration_code':registration_code})
    pair = client.post('/api/auth/login',json=body).json()
    rotated = client.post('/api/auth/refresh',json={'refresh_token':pair['refresh_token']}).json()
    assert client.post('/api/auth/refresh',json={'refresh_token':pair['refresh_token']}).status_code == 401
    assert client.get('/api/auth/me',headers={'Authorization':'Bearer '+rotated['access_token']}).status_code == 401

def test_settings_sessions_and_password_change(client,registration_code):
    body = credentials()
    assert client.post('/api/auth/register', json={**body, 'full_name':'Settings Test','registration_code':registration_code}).status_code == 201
    first = client.post('/api/auth/login', json=body, headers={'User-Agent':'Device One'}).json()
    second = client.post('/api/auth/login', json=body, headers={'User-Agent':'Device Two'}).json()
    auth = {'Authorization':'Bearer '+second['access_token']}
    sessions = client.get('/api/auth/sessions', headers=auth).json()['items']
    assert len(sessions) == 2
    assert sum(row['current'] for row in sessions) == 1
    assert {row['agent'] for row in sessions} == {'Device One','Device Two'}
    assert client.post('/api/auth/password', headers=auth, json={
        'current_password':'incorrect password', 'new_password':secrets.token_urlsafe(20)}).status_code == 401
    new_password = secrets.token_urlsafe(20)
    assert client.post('/api/auth/password', headers=auth, json={
        'current_password':body['password'], 'new_password':new_password}).status_code == 200
    assert client.get('/api/auth/me', headers={'Authorization':'Bearer '+first['access_token']}).status_code == 401
    assert client.get('/api/auth/me', headers=auth).status_code == 200
    assert client.post('/api/auth/login', json=body).status_code == 401
    assert client.post('/api/auth/login', json={**body,'password':new_password}).status_code == 200

def test_demo_guard_and_disabled_user(client,db,registration_code):
    assert client.get('/api/meta').json() == {'demo_mode':True,'message':'Entorno de simulación'}
    client.headers.pop('X-Demo-Confirm')
    assert client.get('/api/meta').status_code == 428
    assert client.post('/api/auth/register',json={}).status_code == 428
    client.headers['X-Demo-Confirm'] = 'true'
    body = credentials()
    user_id = client.post('/api/auth/register',json={**body,'full_name':'Demo','registration_code':registration_code}).json()['id']
    user = db.get(User,user_id); user.is_active=False; db.commit()
    assert client.post('/api/auth/login',json=body).status_code == 401

@pytest.mark.parametrize('key',[None,'a-license-does-not-enable-live'])
def test_live_mode_refused(key):
    with pytest.raises(ValueError): Settings(demo_mode=False,live_license_key=key)
