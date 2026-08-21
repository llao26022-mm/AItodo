"""${message}

Revision ID: ${up_revision}
Revises: ${down_revision | comma,n}
Create Date: ${create_date}
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
${imports if imports else ""}

# 修订标识
revision: str = ${repr(up_revision)}
# 上一个修订
down_revision: Union[str, None] = ${repr(down_revision)}
# 受影响的分支
branch_labels: Union[str, Sequence[str], None] = ${repr(branch_labels)}
# 依赖的其他修订
depends_on: Union[str, Sequence[str], None] = ${repr(depends_on)}


def upgrade() -> None:
    ${upgrades if upgrades else "pass"}


def downgrade() -> None:
    ${downgrades if downgrades else "pass"}
