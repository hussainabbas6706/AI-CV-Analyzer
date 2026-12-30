"""make cv-only processing jobs unique

Revision ID: 0004_unique_cv_processing_job
Revises: 0003_optional_processing_job
"""

from alembic import op


revision = "0004_unique_cv_processing_job"
down_revision = "0003_optional_processing_job"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_index(
        "uq_processing_jobs_cv_only",
        "processing_jobs",
        ["cv_file_id"],
        unique=True,
        postgresql_where=op.f("job_id IS NULL"),
    )


def downgrade() -> None:
    op.drop_index("uq_processing_jobs_cv_only")
