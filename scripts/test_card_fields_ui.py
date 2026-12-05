from pathlib import Path


SOURCE = (Path(__file__).resolve().parents[1] / 'apps/web/components/PaymentsWorkspace.tsx').read_text(encoding='utf-8')


def test_card_form_only_asks_for_data_that_is_saved():
    assert 'card_number_display' not in SOURCE
    assert 'card_expiry_display' not in SOURCE
    assert 'card_cvv_display' not in SOURCE
    assert 'card_last4' in SOURCE
    assert 'Nunca solicitamos' in SOURCE
