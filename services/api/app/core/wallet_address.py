"""Conservative syntax checks for office deposit destinations.

These checks reject obvious wrong-chain or malformed addresses. They do not prove
that a destination is controlled by the office; require an operational review.
"""
import hashlib
import re

BASE58 = '123456789ABCDEFGHJKLMNPQRSTUVWXYZabcdefghijkmnopqrstuvwxyz'


def _base58_bytes(value: str) -> bytes | None:
    number = 0
    for char in value:
        if char not in BASE58:
            return None
        number = number * 58 + BASE58.index(char)
    size = (number.bit_length() + 7) // 8
    return b'\0' * (len(value) - len(value.lstrip('1'))) + number.to_bytes(size, 'big')


def _base58check(value: str, versions: set[int], payload_size: int) -> bool:
    decoded = _base58_bytes(value)
    if decoded is None or len(decoded) != payload_size + 5 or decoded[0] not in versions:
        return False
    checksum = hashlib.sha256(hashlib.sha256(decoded[:-4]).digest()).digest()[:4]
    return decoded[-4:] == checksum


def valid_deposit_address(network: str, address: str) -> bool:
    if network in {'ERC20', 'ARBITRUM', 'OPTIMISM', 'BASE', 'BEP20', 'POLYGON'}:
        return re.fullmatch(r'0x[0-9a-fA-F]{40}', address) is not None
    if network == 'TRC20':
        return len(address) == 34 and _base58check(address, {0x41}, 20)
    if network == 'SOLANA':
        decoded = _base58_bytes(address)
        return decoded is not None and len(decoded) == 32
    if network in {'BITCOIN', 'BTC'}:
        return _base58check(address, {0x00, 0x05}, 20) or _valid_bitcoin_bech32(address)
    if network in {'DOGECOIN', 'DOGE'}:
        return _base58check(address, {0x1e, 0x16}, 20)
    if network in {'XRP LEDGER', 'XRP'}:
        return re.fullmatch(r'r[1-9A-HJ-NP-Za-km-z]{24,34}', address) is not None
    return False


def _valid_bitcoin_bech32(value: str) -> bool:
    # BIP-173/BIP-350 checksum and witness length checks for mainnet bc1 addresses.
    if value.lower() != value and value.upper() != value:
        return False
    value = value.lower()
    if not value.startswith('bc1') or len(value) > 90:
        return False
    alphabet = 'qpzry9x8gf2tvdw0s3jn54khce6mua7l'
    data = value[3:]
    if len(data) < 7 or any(char not in alphabet for char in data):
        return False
    words = [alphabet.index(char) for char in data]
    checksum = 1
    for part in [3, 3, 0, 2, 3] + words:
        top = checksum >> 25
        checksum = ((checksum & 0x1ffffff) << 5) ^ part
        for index, generator in enumerate((0x3b6a57b2, 0x26508e6d, 0x1ea119fa, 0x3d4233dd, 0x2a1462b3)):
            if (top >> index) & 1:
                checksum ^= generator
    witness = words[0]
    if witness > 16 or checksum != (1 if witness == 0 else 0x2bc830a3):
        return False
    bits = 0
    value_bits = 0
    payload = []
    for word in words[1:-6]:
        value_bits = (value_bits << 5) | word
        bits += 5
        if bits >= 8:
            bits -= 8
            payload.append((value_bits >> bits) & 255)
    return (bits < 5 and (value_bits & ((1 << bits) - 1)) == 0
            and 2 <= len(payload) <= 40 and (witness != 0 or len(payload) in (20, 32)))
