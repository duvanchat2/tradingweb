from pathlib import Path

SOURCE = (Path(__file__).resolve().parents[1] / 'apps/web/components/StakeWorkspace.tsx').read_text(encoding='utf-8')


def test_stake_cards_show_presets_and_estimated_return():
    for label in ['25%', '50%', '75%', 'Todo', 'Programa tu ganancia']:
        assert label in SOURCE
    assert 'plan.name' in SOURCE
    assert 'aria-selected' in SOURCE
