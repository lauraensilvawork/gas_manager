from datetime import datetime
from decimal import Decimal
from typing import Literal

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    field_validator
)


class ProdutoBase(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    codigo: str = Field(min_length=1, max_length=20)
    nome: str = Field(min_length=1, max_length=100)
    categoria: Literal["GAS", "AGUA"]

    preco_venda: Decimal = Field(
        default=Decimal("0.00"),
        ge=0,
        max_digits=12,
        decimal_places=2
    )

    preco_vasilhame: Decimal = Field(
        default=Decimal("0.00"),
        ge=0,
        max_digits=12,
        decimal_places=2
    )

    @field_validator("codigo", mode="before")
    @classmethod
    def normalizar_codigo(cls, valor):
        if isinstance(valor, str):
            return valor.strip().upper()
        return valor

    @field_validator("categoria", mode="before")
    @classmethod
    def normalizar_categoria(cls, valor):
        if isinstance(valor, str):
            return valor.strip().upper()
        return valor


class ProdutoCreate(ProdutoBase):
    pass


class ProdutoUpdate(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    nome: str | None = Field(
        default=None,
        min_length=1,
        max_length=100
    )

    preco_venda: Decimal | None = Field(
        default=None,
        ge=0,
        max_digits=12,
        decimal_places=2
    )

    preco_vasilhame: Decimal | None = Field(
        default=None,
        ge=0,
        max_digits=12,
        decimal_places=2
    )

    @field_validator(
        "nome",
        "preco_venda",
        "preco_vasilhame"
    )
    @classmethod
    def validar_nulo(cls, valor):
        if valor is None:
            raise ValueError("O campo não pode ser nulo.")
        return valor


class ProdutoResponse(ProdutoBase):
    model_config = ConfigDict(from_attributes=True)

    id: int
    ativo: bool
    criado_em: datetime
    atualizado_em: datetime