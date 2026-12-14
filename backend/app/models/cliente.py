from datetime import datetime

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    DateTime,
    Integer,
    String,
    func
)
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class Cliente(Base):
    __tablename__ = "clientes"

    __table_args__ = (
        CheckConstraint(
            "cpf IS NULL OR cpf ~ '^[0-9]{11}$'",
            name="ck_clientes_cpf"
        ),
        CheckConstraint(
            "telefone ~ '^[0-9]{10,11}$'",
            name="ck_clientes_telefone"
        ),
        CheckConstraint(
            "cep IS NULL OR cep ~ '^[0-9]{8}$'",
            name="ck_clientes_cep"
        ),
    )

    id: Mapped[int] = mapped_column(
        Integer,
        primary_key=True,
        autoincrement=True
    )

    nome: Mapped[str] = mapped_column(
        String(150),
        nullable=False,
        index=True
    )

    telefone: Mapped[str] = mapped_column(
        String(11),
        nullable=False,
        index=True
    )

    cpf: Mapped[str | None] = mapped_column(
        String(11),
        unique=True,
        nullable=True
    )

    cep: Mapped[str | None] = mapped_column(
        String(8),
        nullable=True
    )

    logradouro: Mapped[str] = mapped_column(
        String(200),
        nullable=False
    )

    numero: Mapped[str] = mapped_column(
        String(20),
        nullable=False
    )

    bairro: Mapped[str] = mapped_column(
        String(100),
        nullable=False
    )

    complemento: Mapped[str | None] = mapped_column(
        String(150),
        nullable=True
    )

    cidade: Mapped[str] = mapped_column(
        String(100),
        nullable=False
    )

    uf: Mapped[str] = mapped_column(
        String(2),
        nullable=False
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