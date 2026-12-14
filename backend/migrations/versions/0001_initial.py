from alembic import op
import sqlalchemy as sa

revision = "0001"
down_revision = None
branch_labels = None
depends_on = None

def upgrade():
    op.create_table("organizations", sa.Column("id", sa.Integer, primary_key=True),
                    sa.Column("name", sa.String(120), nullable=False),
                    sa.Column("slug", sa.String(120), nullable=False, unique=True))
    op.create_table("brands", sa.Column("id", sa.Integer, primary_key=True),
                    sa.Column("organization_id", sa.Integer, sa.ForeignKey("organizations.id"), nullable=False),
                    sa.Column("name", sa.String(120), nullable=False),
                    sa.UniqueConstraint("organization_id", "id"))
    op.create_index("ix_brands_organization_id", "brands", ["organization_id"])
    op.create_table("campaigns", sa.Column("id", sa.Integer, primary_key=True),
                    sa.Column("organization_id", sa.Integer, sa.ForeignKey("organizations.id"), nullable=False),
                    sa.Column("brand_id", sa.Integer, nullable=False),
                    sa.Column("slug", sa.String(120), nullable=False),
                    sa.Column("title", sa.String(200), nullable=False),
                    sa.Column("status", sa.String(20), nullable=False),
                    sa.ForeignKeyConstraint(["organization_id", "brand_id"], ["brands.organization_id", "brands.id"]),
                    sa.UniqueConstraint("organization_id", "slug"))
    op.create_index("ix_campaigns_organization_id", "campaigns", ["organization_id"])

def downgrade():
    op.drop_table("campaigns")
    op.drop_table("brands")
    op.drop_table("organizations")
