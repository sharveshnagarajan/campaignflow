from alembic import op
import sqlalchemy as sa
revision = "0009"
down_revision = "0008"
branch_labels = None
depends_on = None

def upgrade():
    op.add_column("users",sa.Column("verified",sa.Boolean,nullable=False,server_default=sa.false()))
    op.create_table("identity_tokens",sa.Column("token_hash",sa.String(64),primary_key=True),sa.Column("user_id",sa.Integer,sa.ForeignKey("users.id",ondelete="CASCADE"),nullable=False),sa.Column("purpose",sa.String(20),nullable=False),sa.Column("expires",sa.Integer,nullable=False))
    op.create_index("ix_identity_tokens_user_id","identity_tokens",["user_id"])

def downgrade():
    op.drop_table("identity_tokens")
    op.drop_column("users","verified")
