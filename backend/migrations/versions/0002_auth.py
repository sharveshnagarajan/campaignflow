from alembic import op
import sqlalchemy as sa

revision = "0002"
down_revision = "0001"
branch_labels = None
depends_on = None

def upgrade():
    op.create_table("users", sa.Column("id", sa.Integer, primary_key=True),
                    sa.Column("email", sa.String(254), nullable=False, unique=True),
                    sa.Column("password_hash", sa.String(512), nullable=False))
    op.create_table("memberships",
                    sa.Column("user_id", sa.Integer, sa.ForeignKey("users.id"), primary_key=True),
                    sa.Column("organization_id", sa.Integer, sa.ForeignKey("organizations.id"), primary_key=True),
                    sa.Column("role", sa.String(20), nullable=False))
    op.create_table("sessions", sa.Column("token_hash", sa.String(64), primary_key=True),
                    sa.Column("user_id", sa.Integer, sa.ForeignKey("users.id"), nullable=False),
                    sa.Column("expires", sa.Integer, nullable=False))
    op.create_index("ix_sessions_user_id", "sessions", ["user_id"])

def downgrade():
    op.drop_table("sessions")
    op.drop_table("memberships")
    op.drop_table("users")
