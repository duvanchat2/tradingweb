from pathlib import Path


SOURCE = (Path(__file__).resolve().parents[1] / 'apps/web/components/PaymentsWorkspace.tsx').read_text(encoding='utf-8')


def test_deposit_request_is_available_in_payments_workspace():
    assert 'action="deposit_request"' in SOURCE
    assert 'Reportar depósito' in SOURCE
    assert 'name="payment_method_id"' in SOURCE
