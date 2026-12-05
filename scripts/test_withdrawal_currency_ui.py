from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PAGE = (ROOT / 'apps/web/app/(panel)/[...section]/page.tsx').read_text(encoding='utf-8')
FORM = (ROOT / 'apps/web/components/PaymentsWorkspace.tsx').read_text(encoding='utf-8')


def test_withdrawal_uses_real_balance_and_currency_networks():
    assert '<PaymentsWorkspace csrf={csrf} methods={methods} requests={requests.items || []} balances={balances}' in PAGE
    assert 'saldo 0.0000' not in FORM
    assert 'networksByCurrency[withdrawCurrency]' in FORM
