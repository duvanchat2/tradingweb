from types import SimpleNamespace

import pytest
from fastapi import HTTPException

from app.routers.auth import Credentials, Registration, client_ip, enforce_rate_limit, login, register


class Cache:
    def __init__(self):
        self.values = {}
        self.expirations = {}

    def incr(self, key):
        self.values[key] = self.values.get(key, 0) + 1
        return self.values[key]

    def expire(self, key, seconds):
        self.expirations[key] = seconds


def test_rate_limit_sets_window_and_rejects_excess():
    cache = Cache()
    for _ in range(3):
        enforce_rate_limit(cache, 'registration:ip:example', 3, 60)
    assert cache.expirations['registration:ip:example'] == 60
    with pytest.raises(HTTPException) as error:
        enforce_rate_limit(cache, 'registration:ip:example', 3, 60)
    assert error.value.status_code == 429


def test_client_ip_uses_proxy_processed_client_only():
    request = SimpleNamespace(client=SimpleNamespace(host='198.51.100.7'), headers={'x-forwarded-for': '203.0.113.8'})
    assert client_ip(request) == '198.51.100.7'


def test_registration_throttles_invalid_codes_without_database_writes():
    cache = Cache()
    request = SimpleNamespace(client=SimpleNamespace(host='198.51.100.7'))
    db = SimpleNamespace(scalars=lambda _: SimpleNamespace(all=lambda: []))
    for index in range(12):
        body = Registration(email=f'person{index}@example.com', password='correct horse battery staple',
                            full_name='Test', registration_code='ABC123')
        with pytest.raises(HTTPException) as error:
            register(body, request, db, cache)
        assert error.value.status_code == 422
    body = Registration(email='next@example.com', password='correct horse battery staple',
                        full_name='Test', registration_code='ABC123')
    with pytest.raises(HTTPException) as error:
        register(body, request, db, cache)
    assert error.value.status_code == 429


def test_login_throttles_one_account_across_ip_changes():
    cache = Cache()
    db = SimpleNamespace(scalar=lambda _: None)
    body = Credentials(email='person@example.com', password='correct horse battery staple')
    for index in range(12):
        request = SimpleNamespace(client=SimpleNamespace(host=f'198.51.100.{index+1}'))
        with pytest.raises(HTTPException) as error:
            login(body, request, db, cache)
        assert error.value.status_code == 401
    with pytest.raises(HTTPException) as error:
        login(body, SimpleNamespace(client=SimpleNamespace(host='198.51.100.200')), db, cache)
    assert error.value.status_code == 429
