"""add admin accounts, CMS content, SEO overrides and durable media records

Revision ID: 0002_admin_cms_seo_media
Revises: 0001_initial
"""
from alembic import op
import sqlalchemy as sa


revision = "0002_admin_cms_seo_media"
down_revision = "0001_initial"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "admin_users",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("username", sa.String(length=80), nullable=False),
        sa.Column("email", sa.String(length=254), nullable=False),
        sa.Column("password_hash", sa.String(length=255), nullable=False),
        sa.Column("role", sa.String(length=20), nullable=False, server_default="editor"),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("reset_nonce", sa.String(length=64), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("last_login_at", sa.DateTime(timezone=True), nullable=True),
        sa.UniqueConstraint("username"),
        sa.UniqueConstraint("email"),
    )
    op.create_table(
        "admin_login_attempts",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("client_key", sa.String(length=64), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_admin_login_attempts_client_key", "admin_login_attempts", ["client_key"])
    op.create_index("ix_admin_login_attempts_created_at", "admin_login_attempts", ["created_at"])

    op.create_table(
        "media_assets",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("public_id", sa.String(length=255), nullable=False),
        sa.Column("url", sa.Text(), nullable=False),
        sa.Column("resource_type", sa.String(length=20), nullable=False),
        sa.Column("title", sa.String(length=200), nullable=False),
        sa.Column("alt_text", sa.String(length=300), nullable=False, server_default=""),
        sa.Column("created_by_id", sa.Integer(), sa.ForeignKey("admin_users.id", ondelete="SET NULL"), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint("public_id"),
    )

    op.create_table(
        "content_entries",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("kind", sa.String(length=20), nullable=False),
        sa.Column("slug", sa.String(length=160), nullable=False),
        sa.Column("title", sa.String(length=200), nullable=False),
        sa.Column("summary", sa.Text(), nullable=False, server_default=""),
        sa.Column("body", sa.Text(), nullable=False, server_default=""),
        sa.Column("category", sa.String(length=100), nullable=False, server_default=""),
        sa.Column("meta_title", sa.String(length=200), nullable=False, server_default=""),
        sa.Column("meta_description", sa.String(length=320), nullable=False, server_default=""),
        sa.Column("canonical_path", sa.String(length=500), nullable=False, server_default=""),
        sa.Column("cover_media_id", sa.Integer(), sa.ForeignKey("media_assets.id", ondelete="SET NULL"), nullable=True),
        sa.Column("is_published", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("published_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_by_id", sa.Integer(), sa.ForeignKey("admin_users.id", ondelete="SET NULL"), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint("kind", "slug", name="uq_content_kind_slug"),
    )
    op.create_index("ix_content_entries_kind", "content_entries", ["kind"])
    op.create_index("ix_content_entries_is_published", "content_entries", ["is_published"])

    op.create_table(
        "seo_overrides",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("path", sa.String(length=500), nullable=False),
        sa.Column("title", sa.String(length=200), nullable=False, server_default=""),
        sa.Column("description", sa.String(length=320), nullable=False, server_default=""),
        sa.Column("canonical_path", sa.String(length=500), nullable=False, server_default=""),
        sa.Column("is_indexable", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint("path"),
    )

    op.create_table(
        "local_business_profile",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("business_name", sa.String(length=200), nullable=False, server_default=""),
        sa.Column("phone", sa.String(length=30), nullable=False, server_default=""),
        sa.Column("email", sa.String(length=254), nullable=False, server_default=""),
        sa.Column("street_address", sa.String(length=300), nullable=False, server_default=""),
        sa.Column("city", sa.String(length=120), nullable=False, server_default=""),
        sa.Column("region", sa.String(length=120), nullable=False, server_default=""),
        sa.Column("postal_code", sa.String(length=20), nullable=False, server_default=""),
        sa.Column("country_code", sa.String(length=2), nullable=False, server_default="IN"),
        sa.Column("service_area", sa.String(length=200), nullable=False, server_default=""),
        sa.Column("is_verified", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
    )
    with op.batch_alter_table("main_galleryimage") as batch_op:
        batch_op.alter_column("image", existing_type=sa.String(length=100), type_=sa.String(length=500), existing_nullable=False)


def downgrade():
    with op.batch_alter_table("main_galleryimage") as batch_op:
        batch_op.alter_column("image", existing_type=sa.String(length=500), type_=sa.String(length=100), existing_nullable=False)
    op.drop_table("local_business_profile")
    op.drop_table("seo_overrides")
    op.drop_index("ix_content_entries_is_published", table_name="content_entries")
    op.drop_index("ix_content_entries_kind", table_name="content_entries")
    op.drop_table("content_entries")
    op.drop_table("media_assets")
    op.drop_index("ix_admin_login_attempts_created_at", table_name="admin_login_attempts")
    op.drop_index("ix_admin_login_attempts_client_key", table_name="admin_login_attempts")
    op.drop_table("admin_login_attempts")
    op.drop_table("admin_users")
