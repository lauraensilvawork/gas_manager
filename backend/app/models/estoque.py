from datetime import datetime

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Integer,
    func
)

from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class Estoque(Base):

    __tablename__ = "estoque"

    __table_args__ = (
        CheckConstraint(
            "quantidade_cheios >= 0",
            name="ck_estoque_cheios"
        ),
        CheckConstraint(
            "quantidade_vazios >= 0",
            name="ck_estoque_vazios"
        ),
    )

    id: Mapped[int] = mapped_column(
        Integer,
        primary_key=True,
        autoincrement=True
    )

    produto_id: Mapped[int] = mapped_column(
        ForeignKey(
            "produtos.id",
            ondelete="RESTRICT"
        ),
        unique=True,
        nullable=False
    )

    quantidade_cheios: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        server_default="0"
    )

    quantidade_vazios: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        server_default="0"
    )

    inicializado: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        server_default="false"
    )

    criado_em: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now()
    )

    atualizado_em: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
        onupdate=func.now()
    )

    @property
    def quantidade_total(self) -> int:

        return (
            self.quantidade_cheios
            + self.quantidade_vazios
        )