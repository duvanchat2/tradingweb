import pytest
from pydantic import ValidationError

from app.admin.schemas import WalletAction
from app.core.wallet_address import valid_deposit_address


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


def test_deposit_address_checks_network_and_checksum():
    assert valid_deposit_address('ERC20', '0x' + 'a'*40)
    assert not valid_deposit_address('ERC20', 'TJRabPrwbZy45sbavfcjinPJC18kjpRTv8')
    assert valid_deposit_address('TRC20', 'TJRabPrwbZy45sbavfcjinPJC18kjpRTv8')
    assert not valid_deposit_address('TRC20', 'TJRabPrwbZy45sbavfcjinPJC18kjpRTv9')
    assert valid_deposit_address('BITCOIN', '1BoatSLRHtKNngkdXEeobR76b53LETtpyT')
    assert valid_deposit_address('BITCOIN', 'BC1QW508D6QEJXTDG4Y5R3ZARVARY0C5XW7KV8F3T4')
    assert valid_deposit_address('BITCOIN', 'bc1p0xlxvlhemja6c4dqv22uapctqupfhlxm9h8z3k2e72q4k9hcz7vqzk5jj0')
    assert not valid_deposit_address('BITCOIN', '1BoatSLRHtKNngkdXEeobR76b53LETtpyU')
    assert not valid_deposit_address('BITCOIN', 'bc1qw508d6qejxtdg4y5r3zarvary0c5xw7kv8f3t5')
    assert valid_deposit_address('SOLANA', 'DxQ6RYwhfmX66AQCf3B8aL4P9EivuXnf8HQBkFZwZZFJ')
