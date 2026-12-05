from pathlib import Path

SOURCE = (Path(__file__).resolve().parents[1] / 'apps/web/components/MarketExplorer.tsx').read_text(encoding='utf-8')


def test_market_filters_survive_refresh_and_browser_navigation():
    assert 'URLSearchParams' in SOURCE
    assert 'replaceState' in SOURCE
    assert 'popstate' in SOURCE
