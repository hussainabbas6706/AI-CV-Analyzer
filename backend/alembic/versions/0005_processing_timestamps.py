"""add processing timestamps

Revision ID: 0005_processing_timestamps
Revises: 0004_unique_cv_processing_job
"""

from alembic import op
import sqlalchemy as sa


revision = "0005_processing_timestamps"
down_revision = "0004_unique_cv_processing_job"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "processing_jobs",
        sa.Column("processing_started_at", sa.DateTime(timezone=True), nullable=True),
    )
    op.add_column(
        "processing_jobs",
        sa.Column("heartbeat_at", sa.DateTime(timezone=True), nullable=True),
    )


def downgrade() -> None:
    op.drop_column("processing_jobs", "heartbeat_at")
    op.drop_column("processing_jobs", "processing_started_at")
