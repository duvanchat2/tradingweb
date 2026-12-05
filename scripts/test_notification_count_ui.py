from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LAYOUT = (ROOT / 'apps/web/app/(panel)/layout.tsx').read_text(encoding='utf-8')
SHELL = (ROOT / 'apps/web/components/PanelShell.tsx').read_text(encoding='utf-8')


def test_notification_badge_is_based_on_unread_items():
    assert "clientGet('/api/notifications')" in LAYOUT
    assert 'unreadCount' in SHELL
    assert '<i>0</i>' not in SHELL
