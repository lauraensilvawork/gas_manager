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

from sqlalchemy.orm import (
    Mapped,
    mapped_column,
    relationship
)

from app.db.base import Base


class Venda(Base):

    __tablename__ = "vendas"

    __table_args__ = (

        CheckConstraint(
            "valor_total > 0",
            name="ck_vendas_valor_total"
        ),

        CheckConstraint(
            "status IN ('REALIZADA', 'CANCELADA')",
            name="ck_vendas_status"
        ),

        CheckConstraint(
            """
            (
                status = 'REALIZADA'
                AND cancelado_em IS NULL
                AND motivo_cancelamento IS NULL
            )
            OR
            (
                status = 'CANCELADA'
                AND cancelado_em IS NOT NULL
                AND motivo_cancelamento IS NOT NULL
            )
            """,
            name="ck_vendas_cancelamento"
        ),
    )

    id: Mapped[int] = mapped_column(
        Integer,
        primary_key=True,
        autoincrement=True
    )

    cliente_id: Mapped[int | None] = mapped_column(
        ForeignKey(
            "clientes.id",
            ondelete="RESTRICT"
        ),
        nullable=True,
        index=True
    )

    valor_total: Mapped[Decimal] = mapped_column(
        Numeric(14, 2),
        nullable=False
    )

    status: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
        server_default="REALIZADA",
        index=True
    )

    observacao: Mapped[str | None] = mapped_column(
        Text,
        nullable=True
    )

    data_venda: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
        index=True
    )

    cancelado_em: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True
    )

    motivo_cancelamento: Mapped[str | None] = mapped_column(
        Text,
        nullable=True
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

    itens: Mapped[list["ItemVenda"]] = relationship(
        "ItemVenda",
        back_populates="venda",
        order_by="ItemVenda.id"
    )