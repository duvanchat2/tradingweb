from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_form_errors_receive_keyboard_focus():
    for name in ['apps/web/components/ClientActionForm.tsx', 'apps/admin/components/ActionForm.tsx']:
        source = (ROOT / name).read_text(encoding='utf-8')
        assert 'role={error ?' in source
        assert 'noticeRef' in source
        assert 'focus()' in source
