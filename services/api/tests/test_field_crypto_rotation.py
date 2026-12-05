from types import SimpleNamespace

from app.core import field_crypto
from app.core.config import Settings


def test_independent_key_reads_legacy_and_writes_versioned_ciphertext(monkeypatch):
    old = SimpleNamespace(jwt_secret='legacy-jwt-secret-' + 'a'*32, field_encryption_key=None)
    monkeypatch.setattr(field_crypto, 'get_settings', lambda: old)
    legacy = field_crypto.encrypt_field('123456789012')
    assert not legacy.startswith('v2:')

    rotated = SimpleNamespace(jwt_secret=old.jwt_secret, field_encryption_key='new-field-key-' + 'b'*32)
    monkeypatch.setattr(field_crypto, 'get_settings', lambda: rotated)
    assert field_crypto.decrypt_field(legacy) == '123456789012'
    current = field_crypto.encrypt_field('123456789012')
    assert current.startswith('v2:')
    assert field_crypto.decrypt_field(current) == '123456789012'

    changed_jwt = SimpleNamespace(jwt_secret='different-jwt-secret-' + 'c'*32,
                                  field_encryption_key=rotated.field_encryption_key)
    monkeypatch.setattr(field_crypto, 'get_settings', lambda: changed_jwt)
    assert field_crypto.decrypt_field(current) == '123456789012'
    assert field_crypto.decrypt_field(legacy) is None


def test_blank_optional_field_key_preserves_existing_configuration():
    settings = Settings(database_url='postgresql://example:example@localhost/example',
                        redis_url='redis://localhost/15', jwt_secret='a'*32,
                        seed_password='b'*12, field_encryption_key='')
    assert settings.field_encryption_key is None
