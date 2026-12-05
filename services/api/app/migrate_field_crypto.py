"""Re-encrypt legacy bank account fields after configuring FIELD_ENCRYPTION_KEY.

Run once against a backed-up database. The transaction rolls back on any unreadable row.
"""
from sqlalchemy import select

from app.core.config import get_settings
from app.core.db import SessionLocal
from app.core.field_crypto import decrypt_field, encrypt_field
from app.models.schema import PaymentMethod


def main() -> None:
    if not get_settings().field_encryption_key:
        raise RuntimeError('FIELD_ENCRYPTION_KEY must be configured before migration')
    with SessionLocal.begin() as db:
        rows = db.scalars(select(PaymentMethod).where(
            PaymentMethod.bank_account_encrypted.is_not(None)).with_for_update()).all()
        changed = 0
        for row in rows:
            if row.bank_account_encrypted.startswith('v2:'):
                continue
            plaintext = decrypt_field(row.bank_account_encrypted)
            if plaintext is None:
                raise RuntimeError(f'Cannot decrypt payment method {row.id}; migration rolled back')
            row.bank_account_encrypted = encrypt_field(plaintext)
            changed += 1
    print(f'Re-encrypted {changed} payment methods; {len(rows)} inspected')


if __name__ == '__main__':
    main()
