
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
from app.enums.venda import FormaPagamento
from app.enums.financeiro import StatusPagamento


FORMAS_VALIDAS = ", ".join(
    f"'{forma.value}'"
    for forma in FormaPagamento
)

STATUS_VALIDOS = ", ".join(
    f"'{status.value}'"
    for status in StatusPagamento
)


class Pagamento(Base):

    __tablename__ = "pagamentos"

    __table_args__ = (
        CheckConstraint(
            "valor > 0",
            name="ck_pagamentos_valor"
        ),

        CheckConstraint(
            f"forma_pagamento IN ({FORMAS_VALIDAS})",
            name="ck_pagamentos_forma"
        ),

        CheckConstraint(
            f"status IN ({STATUS_VALIDOS})",
            name="ck_pagamentos_status"
        ),

        CheckConstraint(
            """
            (
                status = 'RECEBIDO'
                AND estornado_em IS NULL
                AND motivo_estorno IS NULL
            )
            OR
            (
                status = 'ESTORNADO'
                AND estornado_em IS NOT NULL
                AND motivo_estorno IS NOT NULL
            )
            """,
            name="ck_pagamentos_estorno"
        ),
    )

    id: Mapped[int] = mapped_column(
        Integer,
        primary_key=True,
        autoincrement=True
    )

    conta_receber_id: Mapped[int] = mapped_column(
        ForeignKey(
            "contas_receber.id",
            ondelete="RESTRICT"
        ),
        nullable=False,
        index=True
    )

    forma_pagamento: Mapped[str] = mapped_column(
        String(30),
        nullable=False
    )

    valor: Mapped[Decimal] = mapped_column(
        Numeric(14, 2),
        nullable=False
    )

    status: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
        server_default="RECEBIDO",
        index=True
    )

    data_pagamento: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
        index=True
    )

    observacao: Mapped[str | None] = mapped_column(
        Text,
        nullable=True
    )

    estornado_em: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True
    )

    motivo_estorno: Mapped[str | None] = mapped_column(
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

    conta_receber: Mapped["ContaReceber"] = relationship(
        "ContaReceber",
        back_populates="pagamentos"
    )
