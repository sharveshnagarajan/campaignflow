from alembic import op
import sqlalchemy as sa
revision = "0007"
down_revision = "0006"
branch_labels = None
depends_on = None

def upgrade():
    op.create_table("brand_logos",sa.Column("brand_id",sa.Integer,sa.ForeignKey("brands.id",ondelete="CASCADE"),primary_key=True),sa.Column("asset_id",sa.Integer,sa.ForeignKey("assets.id"),nullable=False))
    op.create_table("campaign_metrics",sa.Column("campaign_id",sa.Integer,sa.ForeignKey("campaigns.id",ondelete="CASCADE"),primary_key=True),sa.Column("views",sa.Integer,nullable=False),sa.Column("enquiries",sa.Integer,nullable=False))

def downgrade():
    op.drop_table("campaign_metrics")
    op.drop_table("brand_logos")
