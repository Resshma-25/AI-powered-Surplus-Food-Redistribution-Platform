"""Food labels and pickup preferences."""
from alembic import op
import sqlalchemy as sa

revision = "0002"
down_revision = "0001"


def upgrade():
    op.add_column("donations", sa.Column("use_by", sa.DateTime()))
    op.add_column("donations", sa.Column("diet", sa.String(40)))
    op.add_column("donation_requests", sa.Column("self_pickup", sa.Boolean(), nullable=False, server_default="0"))


def downgrade():
    op.drop_column("donation_requests", "self_pickup")
    op.drop_column("donations", "diet")
    op.drop_column("donations", "use_by")
