from alembic import op
import sqlalchemy as sa
revision = "0005"
down_revision = "0004"
branch_labels = None
depends_on = None

def upgrade():
    op.create_table("leads", sa.Column("id",sa.Integer,primary_key=True),sa.Column("campaign_id",sa.Integer,sa.ForeignKey("campaigns.id",ondelete="CASCADE"),nullable=False),sa.Column("name",sa.String(120),nullable=False),sa.Column("email",sa.String(254),nullable=False),sa.Column("message",sa.String(2000),nullable=False),sa.Column("status",sa.String(20),nullable=False),sa.Column("created",sa.Integer,nullable=False))
    op.create_index("ix_leads_campaign_id","leads",["campaign_id"])

def downgrade():
    op.drop_table("leads")
