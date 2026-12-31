"""baseline migrated application tables

Revision ID: 0001_initial
Revises:
"""
from alembic import op
import sqlalchemy as sa

revision = "0001_initial"
down_revision = None
branch_labels = None
depends_on = None


BASELINE_COLUMNS = {
    "main_booking": {
        "id", "name", "phone", "email", "event_type", "event_date", "location",
        "message", "status", "created_at", "updated_at",
    },
    "main_testimonial": {
        "id", "name", "location", "event_type", "message", "rating", "image",
        "is_active", "created_at",
    },
    "main_servicereview": {
        "id", "name", "service_type", "rating", "review", "location", "is_active",
        "created_at",
    },
    "main_galleryimage": {
        "id", "title", "image", "category", "caption", "is_active", "order", "created_at",
    },
}


def upgrade():
    inspector = sa.inspect(op.get_bind())
    existing_tables = set(inspector.get_table_names())
    baseline_tables = set(BASELINE_COLUMNS)
    if baseline_tables.issubset(existing_tables):
        for table_name, expected_columns in BASELINE_COLUMNS.items():
            actual_columns = {column["name"] for column in inspector.get_columns(table_name)}
            missing_columns = expected_columns - actual_columns
            if missing_columns:
                raise RuntimeError(
                    f"Existing baseline table {table_name} is missing columns: {', '.join(sorted(missing_columns))}"
                )
        return
    if baseline_tables.intersection(existing_tables):
        raise RuntimeError(
            "The database contains only part of the initial application schema. "
            "Inspect and reconcile it before running migrations."
        )

    op.create_table(
        "main_booking",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("name", sa.String(200), nullable=False),
        sa.Column("phone", sa.String(15), nullable=False),
        sa.Column("email", sa.String(254), nullable=False),
        sa.Column("event_type", sa.String(50), nullable=False),
        sa.Column("event_date", sa.Date(), nullable=False),
        sa.Column("location", sa.String(500), nullable=False),
        sa.Column("message", sa.Text(), nullable=False, server_default=""),
        sa.Column("status", sa.String(20), nullable=False, server_default="pending"),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_table(
        "main_testimonial",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("name", sa.String(200), nullable=False),
        sa.Column("location", sa.String(200), nullable=False, server_default=""),
        sa.Column("event_type", sa.String(100), nullable=False),
        sa.Column("message", sa.Text(), nullable=False),
        sa.Column("rating", sa.Integer(), nullable=False, server_default="5"),
        sa.Column("image", sa.String(100), nullable=True),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_table(
        "main_servicereview",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("name", sa.String(200), nullable=False),
        sa.Column("service_type", sa.String(50), nullable=False),
        sa.Column("rating", sa.Integer(), nullable=False, server_default="5"),
        sa.Column("review", sa.Text(), nullable=False),
        sa.Column("location", sa.String(200), nullable=False, server_default=""),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_table(
        "main_galleryimage",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("title", sa.String(200), nullable=False),
        sa.Column("image", sa.String(100), nullable=False),
        sa.Column("category", sa.String(50), nullable=False, server_default="ceremony"),
        sa.Column("caption", sa.String(300), nullable=False, server_default=""),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("order", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )


def downgrade():
    op.drop_table("main_galleryimage")
    op.drop_table("main_servicereview")
    op.drop_table("main_testimonial")
    op.drop_table("main_booking")
