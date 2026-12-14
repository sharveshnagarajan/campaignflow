from alembic import op
import sqlalchemy as sa
revision = "0008"
down_revision = "0007"
branch_labels = None
depends_on = None

def upgrade():
    op.create_table("audit_events",sa.Column("id",sa.Integer,primary_key=True),sa.Column("actor_id",sa.Integer,nullable=True),sa.Column("organization_id",sa.Integer,nullable=True),sa.Column("action",sa.String(80),nullable=False),sa.Column("created",sa.Integer,nullable=False))

def downgrade():
    op.drop_table("audit_events")
