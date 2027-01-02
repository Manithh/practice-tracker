"""add review date"""
import sqlalchemy as sa
from alembic import op

revision = "0002"
down_revision = "0001"


def upgrade():
    op.add_column("problems", sa.Column("review_on", sa.Date, nullable=True))
    # Problems saved before this change are due straight away
    op.execute("UPDATE problems SET review_on = CURRENT_DATE")


def downgrade():
    op.drop_column("problems", "review_on")
