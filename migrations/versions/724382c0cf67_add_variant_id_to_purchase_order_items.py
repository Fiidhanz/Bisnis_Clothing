"""add variant_id to purchase_order_items

Revision ID: 724382c0cf67
Revises: 45fcd63efd29
Create Date: 2026-01-06 12:55:46.836829
"""

from alembic import op
import sqlalchemy as sa

# revision identifiers, used by Alembic.
revision = '724382c0cf67'
down_revision = '45fcd63efd29'
branch_labels = None
depends_on = None


def upgrade():
    # ✅ Tambah kolom variant_id ke purchase_order_items
    op.add_column(
        'purchase_order_items',
        sa.Column('variant_id', sa.Integer(), nullable=True)
    )

    # (OPSIONAL tapi disarankan) tambahkan foreign key
    op.create_foreign_key(
        'fk_purchase_order_items_variant',
        'purchase_order_items',
        'product_variants',
        ['variant_id'],
        ['id'],
        ondelete='SET NULL'
    )


def downgrade():
    # Hapus foreign key dulu
    op.drop_constraint(
        'fk_purchase_order_items_variant',
        'purchase_order_items',
        type_='foreignkey'
    )

    # Hapus kolom variant_id
    op.drop_column('purchase_order_items', 'variant_id')
