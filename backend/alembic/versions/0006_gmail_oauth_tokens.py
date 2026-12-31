"""add encrypted oauth token columns and default job to gmail_accounts

Revision ID: 0006_gmail_oauth_tokens
Revises: 0005_processing_timestamps
"""

from alembic import op
import sqlalchemy as sa


revision = "0006_gmail_oauth_tokens"
down_revision = "0005_processing_timestamps"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("gmail_accounts", sa.Column("encrypted_access_token", sa.Text(), nullable=True))
    op.add_column("gmail_accounts", sa.Column("encrypted_refresh_token", sa.Text(), nullable=True))
    op.add_column("gmail_accounts", sa.Column("token_expiry", sa.DateTime(timezone=True), nullable=True))
    op.add_column("gmail_accounts", sa.Column("scopes", sa.Text(), nullable=True))
    op.add_column("gmail_accounts", sa.Column("default_job_id", sa.BigInteger(), nullable=True))
    op.create_foreign_key(
        "fk_gmail_accounts_default_job_id",
        "gmail_accounts",
        "jobs",
        ["default_job_id"],
        ["id"],
        ondelete="SET NULL",
    )


def downgrade() -> None:
    op.drop_constraint("fk_gmail_accounts_default_job_id", "gmail_accounts", type_="foreignkey")
    op.drop_column("gmail_accounts", "default_job_id")
    op.drop_column("gmail_accounts", "scopes")
    op.drop_column("gmail_accounts", "token_expiry")
    op.drop_column("gmail_accounts", "encrypted_refresh_token")
    op.drop_column("gmail_accounts", "encrypted_access_token")
