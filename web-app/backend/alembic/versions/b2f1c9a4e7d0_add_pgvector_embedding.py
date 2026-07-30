"""add pgvector extension and products.embedding column

Revision ID: b2f1c9a4e7d0
Revises: 88ac5a76dbae
Create Date: 2026-07-29

Embeddings are generated locally (fastembed / BAAI bge-small, 384 dims) for
semantic product search. Requires the pgvector Postgres image.
"""

from alembic import op

revision = "b2f1c9a4e7d0"
down_revision = "88ac5a76dbae"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("CREATE EXTENSION IF NOT EXISTS vector")
    op.execute("ALTER TABLE products ADD COLUMN IF NOT EXISTS embedding vector(384)")


def downgrade() -> None:
    op.execute("ALTER TABLE products DROP COLUMN IF EXISTS embedding")
