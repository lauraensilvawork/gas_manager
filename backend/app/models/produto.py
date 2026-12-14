from datetime import datetime
from decimal import Decimal

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    DateTime,
    Integer,
    Numeric,
    String,
    func
)
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class Produto(Base):
    __tablename__ = "produtos"

    __table_args__ = (
        CheckConstraint(
            "preco_venda >= 0",
            name="ck_produtos_preco_venda"
        ),
        CheckConstraint(
            "preco_vasilhame >= 0",
            name="ck_produtos_preco_vasilhame"
        ),
        CheckConstraint(
            "categoria IN ('GAS', 'AGUA')",
            name="ck_produtos_categoria"
        ),
    )

    id: Mapped[int] = mapped_column(
        Integer,
        primary_key=True,
        autoincrement=True
    )

    codigo: Mapped[str] = mapped_column(
        String(20),
        unique=True,
        nullable=False
    )

    nome: Mapped[str] = mapped_column(
        String(100),
        nullable=False
    )

    categoria: Mapped[str] = mapped_column(
        String(20),
        nullable=False
    )

    preco_venda: Mapped[Decimal] = mapped_column(
        Numeric(12, 2),
        nullable=False,
        server_default="0"
    )

    preco_vasilhame: Mapped[Decimal] = mapped_column(
        Numeric(12, 2),
        nullable=False,
        server_default="0"
    )

    ativo: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        server_default="true"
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
