
from datetime import date, datetime
from decimal import Decimal

from sqlalchemy import (
    CheckConstraint,
    Date,
    DateTime,
    ForeignKey,
    Integer,
    Numeric,
    Text,
    func
)

from sqlalchemy.orm import (
    Mapped,
    mapped_column,
    relationship
)

from app.db.base import Base


class ContaReceber(Base):

    __tablename__ = "contas_receber"

    __table_args__ = (
        CheckConstraint(
            "valor_original > 0",
            name="ck_contas_receber_valor"
        ),

        CheckConstraint(
            """
            (cancelado_em IS NULL
             AND motivo_cancelamento IS NULL)
            OR
            (cancelado_em IS NOT NULL
             AND motivo_cancelamento IS NOT NULL)
            """,
            name="ck_contas_receber_cancelamento"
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
        unique=True
    )

    valor_original: Mapped[Decimal] = mapped_column(
        Numeric(14, 2),
        nullable=False
    )

    data_vencimento: Mapped[date | None] = mapped_column(
        Date,
        nullable=True,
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

    pagamentos: Mapped[list["Pagamento"]] = relationship(
        "Pagamento",
        back_populates="conta_receber",
        order_by="Pagamento.id"
    )
