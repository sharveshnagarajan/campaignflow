from alembic import op
import sqlalchemy as sa
revision = "0006"
down_revision = "0005"
branch_labels = None
depends_on = None

def upgrade():
    op.create_table("assets",sa.Column("id",sa.Integer,primary_key=True),sa.Column("organization_id",sa.Integer,sa.ForeignKey("organizations.id"),nullable=False),sa.Column("name",sa.String(120),nullable=False),sa.Column("content",sa.LargeBinary,nullable=False))
    op.create_index("ix_assets_organization_id","assets",["organization_id"])

def downgrade():
    op.drop_table("assets")
