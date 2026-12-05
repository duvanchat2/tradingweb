from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ADMIN = (ROOT / 'apps/admin/components/AdminChrome.tsx').read_text(encoding='utf-8')
CLIENT = (ROOT / 'apps/web/components/PanelShell.tsx').read_text(encoding='utf-8')


def test_language_controls_are_interactive_and_honest_about_scope():
    assert 'tradingweb-admin-language' in ADMIN
    assert 'Idioma del menú' in ADMIN
    assert 'Idioma del menú' in CLIENT
    for language in ['ES', 'EN', 'PT']:
        assert language in ADMIN
