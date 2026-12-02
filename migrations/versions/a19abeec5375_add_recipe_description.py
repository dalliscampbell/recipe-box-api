"""add recipe description

Revision ID: a19abeec5375
Revises: 784b363d2ed3
Create Date: 2026-12-02 01:41:09.011647

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = 'a19abeec5375'
down_revision = '784b363d2ed3'
branch_labels = None
depends_on = None


def upgrade():
    # dev.db was stamped at the baseline without the recipes.owner_id foreign key,
    # so add it only where it is missing (a fresh database already has it).
    insp = sa.inspect(op.get_bind())
    has_fk = any(
        fk["constrained_columns"] == ["owner_id"] and fk["referred_table"] == "users"
        for fk in insp.get_foreign_keys("recipes")
    )

    with op.batch_alter_table("recipes", schema=None) as batch_op:
        batch_op.add_column(
            sa.Column("description", sa.Text(), server_default="", nullable=False)
        )
        if not has_fk:
            batch_op.create_foreign_key(
                "fk_recipes_owner_id_users", "users", ["owner_id"], ["id"]
            )


def downgrade():
    # The foreign key is left in place: the baseline declares it, so removing
    # it here would make the database disagree with the baseline revision.
    with op.batch_alter_table("recipes", schema=None) as batch_op:
        batch_op.drop_column("description")