from datetime import datetime
from decimal import Decimal

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    ForeignKey,
    Integer,
    Numeric,
    String,
    func
)

from sqlalchemy.orm import (
    Mapped,
    mapped_column,
    relationship
)

from app.db.base import Base


class ItemVenda(Base):

    __tablename__ = "itens_venda"

    __table_args__ = (

        CheckConstraint(
            "quantidade > 0",
            name="ck_itens_venda_quantidade"
        ),

        CheckConstraint(
            "valor_unitario >= 0",
            name="ck_itens_venda_valor_unitario"
        ),

        CheckConstraint(
            "valor_vasilhame >= 0",
            name="ck_itens_venda_valor_vasilhame"
        ),

        CheckConstraint(
            "valor_total > 0",
            name="ck_itens_venda_valor_total"
        ),

        CheckConstraint(
            "tipo_venda IN ('COM_TROCA', 'SEM_TROCA')",
            name="ck_itens_venda_tipo"
        ),

        CheckConstraint(
            """
            tipo_venda <> 'COM_TROCA'
            OR valor_vasilhame = 0
            """,
            name="ck_itens_venda_troca"
        ),

        CheckConstraint(
            """
            valor_total = quantidade *
            (valor_unitario + valor_vasilhame)
            """,
            name="ck_itens_venda_calculo_total"
        ),
    )

    id: Mapped[int] = mapped_column(
        Integer,
        primary_key=True,
        autoincrement=True
    )

    venda_id: Mapped[int] = mapped_column(
        ForeignKey(
            "vendas.id",
            ondelete="RESTRICT"
        ),
        nullable=False,
        index=True
    )

    produto_id: Mapped[int] = mapped_column(
        ForeignKey(
            "produtos.id",
            ondelete="RESTRICT"
        ),
        nullable=False,
        index=True
    )

    tipo_venda: Mapped[str] = mapped_column(
        String(20),
        nullable=False
    )

    quantidade: Mapped[int] = mapped_column(
        Integer,
        nullable=False
    )

    valor_unitario: Mapped[Decimal] = mapped_column(
        Numeric(12, 2),
        nullable=False
    )

    valor_vasilhame: Mapped[Decimal] = mapped_column(
        Numeric(12, 2),
        nullable=False,
        server_default="0"
    )

    valor_total: Mapped[Decimal] = mapped_column(
        Numeric(14, 2),
        nullable=False
    )

    criado_em: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now()
    )

    venda: Mapped["Venda"] = relationship(
        "Venda",
        back_populates="itens"
    )