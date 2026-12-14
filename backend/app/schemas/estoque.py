from datetime import datetime
from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from app.enums.estoque import TipoMovimentacao


class EstoqueBase(BaseModel):

    model_config = ConfigDict(
        extra="forbid",
        str_strip_whitespace=True
    )

    produto_id: int = Field(gt=0)


class EstoqueInicial(EstoqueBase):

    quantidade_cheios: int = Field(ge=0)
    quantidade_vazios: int = Field(ge=0)

    observacao: str | None = Field(
        default=None,
        max_length=500
    )


class ReabastecimentoCreate(EstoqueBase):

    quantidade: int = Field(gt=0)

    custo_unitario: Decimal = Field(
        ge=0,
        max_digits=12,
        decimal_places=2
    )

    observacao: str | None = Field(
        default=None,
        max_length=500
    )


class AquisicaoVasilhame(EstoqueBase):

    quantidade: int = Field(gt=0)

    estado: Literal["CHEIO", "VAZIO"]

    custo_unitario: Decimal = Field(
        ge=0,
        max_digits=12,
        decimal_places=2
    )

    observacao: str | None = Field(
        default=None,
        max_length=500
    )


class RetiradaVasilhame(EstoqueBase):

    quantidade: int = Field(gt=0)

    estado: Literal["CHEIO", "VAZIO"]

    observacao: str = Field(
        min_length=3,
        max_length=500
    )


class AjusteInventario(EstoqueBase):

    quantidade_cheios: int = Field(ge=0)
    quantidade_vazios: int = Field(ge=0)

    observacao: str = Field(
        min_length=3,
        max_length=500
    )


class EstoqueResponse(BaseModel):

    model_config = ConfigDict(from_attributes=True)

    produto_id: int
    codigo: str
    nome: str
    categoria: str
    ativo: bool

    quantidade_cheios: int
    quantidade_vazios: int
    quantidade_total: int

    inicializado: bool

    atualizado_em: datetime | None = None


class MovimentacaoResponse(BaseModel):

    model_config = ConfigDict(from_attributes=True)

    id: int
    produto_id: int

    tipo: TipoMovimentacao

    variacao_cheios: int
    variacao_vazios: int

    saldo_cheios_anterior: int
    saldo_vazios_anterior: int

    saldo_cheios_posterior: int
    saldo_vazios_posterior: int

    custo_unitario: Decimal | None
    custo_total: Decimal | None

    observacao: str | None

    criado_em: datetime