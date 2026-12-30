"""make processing job criteria optional

Revision ID: 0003_optional_processing_job
Revises: 0002_add_cv_owner
"""

from alembic import op
import sqlalchemy as sa


revision = "0003_optional_processing_job"
down_revision = "0002_add_cv_owner"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.alter_column(
        "processing_jobs",
        "job_id",
        existing_type=sa.BigInteger(),
        nullable=True,
    )


def downgrade() -> None:
    op.execute("DELETE FROM processing_jobs WHERE job_id IS NULL")
    op.alter_column(
        "processing_jobs",
        "job_id",
        existing_type=sa.BigInteger(),
        nullable=False,
    )
