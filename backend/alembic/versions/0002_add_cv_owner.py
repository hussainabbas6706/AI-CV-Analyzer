"""add cv file owner

Revision ID: 0002_add_cv_owner
Revises: 0001_initial_schema
"""

from alembic import op
import sqlalchemy as sa


revision = "0002_add_cv_owner"
down_revision = "0001_initial_schema"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("cv_files", sa.Column("owner_id", sa.BigInteger(), nullable=True))
    op.execute("UPDATE cv_files SET owner_id = (SELECT id FROM users LIMIT 1)")
    op.alter_column("cv_files", "owner_id", existing_type=sa.BigInteger(), nullable=False)
    op.create_foreign_key(
        "fk_cv_files_owner_id_users",
        "cv_files",
        "users",
        ["owner_id"],
        ["id"],
        ondelete="CASCADE",
    )
    op.create_index("ix_cv_files_owner_id", "cv_files", ["owner_id"])


def downgrade() -> None:
    op.drop_index("ix_cv_files_owner_id", "cv_files")
    op.drop_constraint("fk_cv_files_owner_id_users", "cv_files", type_="foreignkey")
    op.drop_column("cv_files", "owner_id")
