"""initial m2 schema

Revision ID: 0001_initial_schema
Revises:
"""

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql


revision = "0001_initial_schema"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "users",
        sa.Column("id", sa.BigInteger(), sa.Identity(), nullable=False),
        sa.Column("public_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("email", sa.String(length=320), nullable=False),
        sa.Column("display_name", sa.String(length=200), nullable=False),
        sa.Column("password_hash", sa.String(length=255)),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.text("true")),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_users")),
        sa.UniqueConstraint("email", name=op.f("uq_users_email")),
        sa.UniqueConstraint("public_id", name=op.f("uq_users_public_id")),
    )

    op.create_table(
        "jobs",
        sa.Column("id", sa.BigInteger(), sa.Identity(), nullable=False),
        sa.Column("public_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("owner_id", sa.BigInteger(), nullable=False),
        sa.Column("title", sa.String(length=300), nullable=False),
        sa.Column("description", sa.Text()),
        sa.Column("status", sa.String(length=30), nullable=False, server_default="draft"),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.CheckConstraint("status IN ('draft', 'active', 'closed', 'archived')", name="valid_status"),
        sa.ForeignKeyConstraint(["owner_id"], ["users.id"], name=op.f("fk_jobs_owner_id_users"), ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_jobs")),
        sa.UniqueConstraint("public_id", name=op.f("uq_jobs_public_id")),
    )

    op.create_table(
        "job_criteria",
        sa.Column("id", sa.BigInteger(), sa.Identity(), nullable=False),
        sa.Column("public_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("job_id", sa.BigInteger(), nullable=False),
        sa.Column("version", sa.Integer(), nullable=False),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.text("true")),
        sa.Column("criteria", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.ForeignKeyConstraint(["job_id"], ["jobs.id"], name=op.f("fk_job_criteria_job_id_jobs"), ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_job_criteria")),
        sa.UniqueConstraint("job_id", "version", name="uq_job_criteria_job_version"),
        sa.UniqueConstraint("public_id", name=op.f("uq_job_criteria_public_id")),
    )

    op.create_table(
        "criteria_requirements",
        sa.Column("id", sa.BigInteger(), sa.Identity(), nullable=False),
        sa.Column("public_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("criteria_id", sa.BigInteger(), nullable=False),
        sa.Column("requirement_text", sa.Text(), nullable=False),
        sa.Column("requirement_type", sa.String(length=50), nullable=False),
        sa.Column("importance", sa.String(length=20), nullable=False),
        sa.ForeignKeyConstraint(["criteria_id"], ["job_criteria.id"], name=op.f("fk_criteria_requirements_criteria_id_job_criteria"), ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_criteria_requirements")),
        sa.UniqueConstraint("public_id", name=op.f("uq_criteria_requirements_public_id")),
    )

    op.create_table(
        "resumes",
        sa.Column("id", sa.BigInteger(), sa.Identity(), nullable=False),
        sa.Column("public_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("name", sa.String(length=300)),
        sa.Column("email", sa.String(length=320)),
        sa.Column("phone", sa.String(length=50)),
        sa.Column("extracted_data", postgresql.JSONB(astext_type=sa.Text())),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_resumes")),
        sa.UniqueConstraint("public_id", name=op.f("uq_resumes_public_id")),
    )

    op.create_table(
        "cv_files",
        sa.Column("id", sa.BigInteger(), sa.Identity(), nullable=False),
        sa.Column("public_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("resume_id", sa.BigInteger()),
        sa.Column("storage_key", sa.String(length=1000), nullable=False),
        sa.Column("original_filename", sa.String(length=500), nullable=False),
        sa.Column("mime_type", sa.String(length=100), nullable=False),
        sa.Column("size_bytes", sa.BigInteger(), nullable=False),
        sa.Column("source", sa.String(length=30), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.ForeignKeyConstraint(["resume_id"], ["resumes.id"], name=op.f("fk_cv_files_resume_id_resumes"), ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_cv_files")),
        sa.UniqueConstraint("public_id", name=op.f("uq_cv_files_public_id")),
        sa.UniqueConstraint("storage_key", name=op.f("uq_cv_files_storage_key")),
    )

    op.create_table(
        "processing_jobs",
        sa.Column("id", sa.BigInteger(), sa.Identity(), nullable=False),
        sa.Column("public_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("cv_file_id", sa.BigInteger(), nullable=False),
        sa.Column("job_id", sa.BigInteger(), nullable=False),
        sa.Column("status", sa.String(length=30), nullable=False, server_default="pending"),
        sa.Column("attempt_count", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("error_message", sa.Text()),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.CheckConstraint("status IN ('pending', 'processing', 'processed', 'failed')", name="valid_status"),
        sa.ForeignKeyConstraint(["cv_file_id"], ["cv_files.id"], name=op.f("fk_processing_jobs_cv_file_id_cv_files"), ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["job_id"], ["jobs.id"], name=op.f("fk_processing_jobs_job_id_jobs"), ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_processing_jobs")),
        sa.UniqueConstraint("cv_file_id", "job_id", name="uq_processing_jobs_cv_file_job"),
        sa.UniqueConstraint("public_id", name=op.f("uq_processing_jobs_public_id")),
    )

    op.create_table(
        "analysis_results",
        sa.Column("id", sa.BigInteger(), sa.Identity(), nullable=False),
        sa.Column("public_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("processing_job_id", sa.BigInteger(), nullable=False),
        sa.Column("resume_id", sa.BigInteger(), nullable=False),
        sa.Column("job_id", sa.BigInteger(), nullable=False),
        sa.Column("score", sa.Numeric(5, 2)),
        sa.Column("structured_output", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("explanation", sa.Text()),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.ForeignKeyConstraint(["job_id"], ["jobs.id"], name=op.f("fk_analysis_results_job_id_jobs"), ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["processing_job_id"], ["processing_jobs.id"], name=op.f("fk_analysis_results_processing_job_id_processing_jobs"), ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["resume_id"], ["resumes.id"], name=op.f("fk_analysis_results_resume_id_resumes"), ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_analysis_results")),
        sa.UniqueConstraint("processing_job_id", name=op.f("uq_analysis_results_processing_job_id")),
        sa.UniqueConstraint("public_id", name=op.f("uq_analysis_results_public_id")),
    )

    op.create_table(
        "resume_chunks",
        sa.Column("id", sa.BigInteger(), sa.Identity(), nullable=False),
        sa.Column("resume_id", sa.BigInteger(), nullable=False),
        sa.Column("chunk_index", sa.Integer(), nullable=False),
        sa.Column("chunk_text", sa.Text(), nullable=False),
        sa.Column("embedding", postgresql.JSONB(astext_type=sa.Text())),
        sa.Column("embedding_model", sa.String(length=200)),
        sa.ForeignKeyConstraint(["resume_id"], ["resumes.id"], name=op.f("fk_resume_chunks_resume_id_resumes"), ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_resume_chunks")),
    )

    op.create_table(
        "gmail_accounts",
        sa.Column("id", sa.BigInteger(), sa.Identity(), nullable=False),
        sa.Column("public_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("user_id", sa.BigInteger(), nullable=False),
        sa.Column("google_account_id", sa.String(length=255), nullable=False),
        sa.Column("email_address", sa.String(length=320), nullable=False),
        sa.Column("status", sa.String(length=30), nullable=False, server_default="active"),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], name=op.f("fk_gmail_accounts_user_id_users"), ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_gmail_accounts")),
        sa.UniqueConstraint("google_account_id", name=op.f("uq_gmail_accounts_google_account_id")),
        sa.UniqueConstraint("public_id", name=op.f("uq_gmail_accounts_public_id")),
    )

    op.create_table(
        "gmail_emails",
        sa.Column("id", sa.BigInteger(), sa.Identity(), nullable=False),
        sa.Column("public_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("gmail_account_id", sa.BigInteger(), nullable=False),
        sa.Column("gmail_message_id", sa.String(length=255), nullable=False),
        sa.Column("subject", sa.String(length=1000)),
        sa.Column("sender", sa.String(length=320)),
        sa.Column("received_at", sa.DateTime(timezone=True)),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.ForeignKeyConstraint(["gmail_account_id"], ["gmail_accounts.id"], name=op.f("fk_gmail_emails_gmail_account_id_gmail_accounts"), ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_gmail_emails")),
        sa.UniqueConstraint("gmail_message_id", name=op.f("uq_gmail_emails_gmail_message_id")),
        sa.UniqueConstraint("public_id", name=op.f("uq_gmail_emails_public_id")),
    )

    op.create_table(
        "gmail_email_attachments",
        sa.Column("id", sa.BigInteger(), sa.Identity(), nullable=False),
        sa.Column("public_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("gmail_email_id", sa.BigInteger(), nullable=False),
        sa.Column("gmail_attachment_id", sa.String(length=255), nullable=False),
        sa.Column("filename", sa.String(length=500), nullable=False),
        sa.Column("mime_type", sa.String(length=100)),
        sa.Column("cv_file_id", sa.BigInteger()),
        sa.Column("processing_status", sa.String(length=30), nullable=False, server_default="pending"),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.ForeignKeyConstraint(["cv_file_id"], ["cv_files.id"], name=op.f("fk_gmail_email_attachments_cv_file_id_cv_files"), ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["gmail_email_id"], ["gmail_emails.id"], name=op.f("fk_gmail_email_attachments_gmail_email_id_gmail_emails"), ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_gmail_email_attachments")),
        sa.UniqueConstraint("gmail_email_id", "gmail_attachment_id", name="uq_gmail_attachment"),
        sa.UniqueConstraint("public_id", name=op.f("uq_gmail_email_attachments_public_id")),
    )

    op.create_index("ix_jobs_owner_id", "jobs", ["owner_id"])
    op.create_index("ix_processing_jobs_status", "processing_jobs", ["status"])
    op.create_index("ix_processing_jobs_job_id", "processing_jobs", ["job_id"])
    op.create_index("ix_cv_files_resume_id", "cv_files", ["resume_id"])
    op.create_index("ix_gmail_emails_account_id", "gmail_emails", ["gmail_account_id"])


def downgrade() -> None:
    for index in ("ix_gmail_emails_account_id", "ix_cv_files_resume_id", "ix_processing_jobs_job_id", "ix_processing_jobs_status", "ix_jobs_owner_id"):
        op.drop_index(index)
    for table in (
        "gmail_email_attachments",
        "gmail_emails",
        "gmail_accounts",
        "resume_chunks",
        "analysis_results",
        "processing_jobs",
        "cv_files",
        "resumes",
        "criteria_requirements",
        "job_criteria",
        "jobs",
        "users",
    ):
        op.drop_table(table)
