from alembic import op
import sqlalchemy as sa

revision = "0002"
down_revision = "0001"


def upgrade():
    op.create_table(
        "users",
        sa.Column("role", sa.String, primary_key=True),
        sa.Column("salt", sa.String, nullable=False),
        sa.Column("digest", sa.String, nullable=False),
    )
    op.create_table(
        "flight_events",
        sa.Column(
            "session",
            sa.String,
            sa.ForeignKey("simulation_sessions.id"),
            primary_key=True,
        ),
        sa.Column("sequence", sa.Integer, primary_key=True),
        sa.Column(
            "revision", sa.Integer, sa.ForeignKey("frames.revision"), nullable=False
        ),
        sa.Column("time", sa.String, nullable=False),
        sa.Column("resource", sa.String),
        sa.Column("message", sa.String, nullable=False),
    )
    op.create_index("by_flight", "flight_events", ["session", "resource", "sequence"])
    op.create_table(
        "analysis_results",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column(
            "revision", sa.Integer, sa.ForeignKey("frames.revision"), nullable=False
        ),
        sa.Column("kind", sa.String, nullable=False),
        sa.Column("payload", sa.Text, nullable=False),
    )


def downgrade():
    for table in ("analysis_results", "flight_events", "users"):
        op.drop_table(table)
