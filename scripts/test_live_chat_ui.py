from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CHAT = (ROOT / 'apps/web/components/LiveChat.tsx').read_text(encoding='utf-8')


def test_chat_fetches_new_messages_and_avoids_false_presence():
    assert "fetch('/app/backend/chat'" in CHAT
    assert 'setInterval' in CHAT
    assert 'EN ESPERA' not in CHAT
    assert (ROOT / 'apps/web/app/backend/chat/route.ts').exists()
