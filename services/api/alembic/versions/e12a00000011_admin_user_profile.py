"""Per-client permissions and visible dashboard note."""
import sqlalchemy as sa
from alembic import op

revision = 'e12a00000011'
down_revision = 'd24a00000010'
branch_labels = None
depends_on = None


def upgrade():
    for name in ('can_buy', 'can_sell', 'can_send', 'can_swap', 'can_stake'):
        op.add_column('users', sa.Column(name, sa.Boolean(), nullable=False, server_default=sa.true()))
    op.add_column('users', sa.Column('dashboard_note', sa.Text(), nullable=True))


def downgrade():
    op.drop_column('users', 'dashboard_note')
    for name in ('can_stake', 'can_swap', 'can_send', 'can_sell', 'can_buy'):
        op.drop_column('users', name)
