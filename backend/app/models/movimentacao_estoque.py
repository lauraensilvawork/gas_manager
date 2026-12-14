from datetime import datetime
from decimal import Decimal

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    ForeignKey,
    Integer,
    Numeric,
    String,
    Text,
    func
)

from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base
from app.enums.estoque import TipoMovimentacao


TIPOS_VALIDOS = ", ".join(
    f"'{tipo.value}'"
    for tipo in TipoMovimentacao
)


class MovimentacaoEstoque(Base):

    __tablename__ = "movimentacoes_estoque"

    __table_args__ = (

        CheckConstraint(
            f"tipo IN ({TIPOS_VALIDOS})",
            name="ck_movimentacao_tipo"
        ),

        CheckConstraint(
            "saldo_cheios_anterior >= 0",
            name="ck_mov_cheios_anterior"
        ),

        CheckConstraint(
            "saldo_vazios_anterior >= 0",
            name="ck_mov_vazios_anterior"
        ),

        CheckConstraint(
            "saldo_cheios_posterior >= 0",
            name="ck_mov_cheios_posterior"
        ),

        CheckConstraint(
            "saldo_vazios_posterior >= 0",
            name="ck_mov_vazios_posterior"
        ),

        CheckConstraint(
            "saldo_cheios_posterior = "
            "saldo_cheios_anterior + variacao_cheios",
            name="ck_mov_consistencia_cheios"
        ),

        CheckConstraint(
            "saldo_vazios_posterior = "
            "saldo_vazios_anterior + variacao_vazios",
            name="ck_mov_consistencia_vazios"
        ),

        CheckConstraint(
            "custo_unitario >= 0",
            name="ck_mov_custo_unitario"
        ),

        CheckConstraint(
            "custo_total >= 0",
            name="ck_mov_custo_total"
        ),

        CheckConstraint(
            "(custo_unitario IS NULL) = "
            "(custo_total IS NULL)",
            name="ck_mov_custos_preenchidos"
        ),

        CheckConstraint(
            "tipo = 'SALDO_INICIAL' OR "
            "variacao_cheios <> 0 OR "
            "variacao_vazios <> 0",
            name="ck_mov_variacao"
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
        nullable=False,
        index=True
    )

    item_venda_id: Mapped[int | None] = mapped_column(
        ForeignKey(
            "itens_venda.id",
            ondelete="RESTRICT"
        ),
        nullable=True,
        index=True
    )

    tipo: Mapped[str] = mapped_column(
        String(40),
        nullable=False,
        index=True
    )

    variacao_cheios: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        server_default="0"
    )

    variacao_vazios: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        server_default="0"
    )

    saldo_cheios_anterior: Mapped[int] = mapped_column(
        Integer,
        nullable=False
    )

    saldo_vazios_anterior: Mapped[int] = mapped_column(
        Integer,
        nullable=False
    )

    saldo_cheios_posterior: Mapped[int] = mapped_column(
        Integer,
        nullable=False
    )

    saldo_vazios_posterior: Mapped[int] = mapped_column(
        Integer,
        nullable=False
    )

    custo_unitario: Mapped[Decimal | None] = mapped_column(
        Numeric(12, 2),
        nullable=True
    )

    custo_total: Mapped[Decimal | None] = mapped_column(
        Numeric(14, 2),
        nullable=True
    )

    observacao: Mapped[str | None] = mapped_column(
        Text,
        nullable=True
    )

    criado_em: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
        index=True
    )