import pytest
from pydantic import ValidationError

from app.admin.schemas import WalletAction


def wallet(**overrides):
    return {'action':'deposit_wallet_save', 'currency':'USDT', 'network':'TRC20',
            'address':'TValidSyntheticWallet', **overrides}


def test_wallet_rejects_currency_network_mismatch():
    with pytest.raises(ValidationError):
        WalletAction.model_validate(wallet(currency='BTC', network='TRC20'))


def test_wallet_rejects_whitespace_in_address():
    with pytest.raises(ValidationError):
        WalletAction.model_validate(wallet(address='bad address'))


def test_wallet_accepts_supported_networks():
    assert WalletAction.model_validate(wallet(currency='BTC', network='BITCOIN')).network == 'BITCOIN'
    assert WalletAction.model_validate(wallet(currency='ETH', network='BASE')).network == 'BASE'
