
from datetime import date, datetime
from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field

from app.enums.venda import FormaPagamento
from app.enums.financeiro import (
    StatusFinanceiro,
    StatusPagamento
)


class PagamentoCreate(BaseModel):
    model_config = ConfigDict(
        extra="forbid",
        str_strip_whitespace=True
    )

    forma_pagamento: FormaPagamento

    valor: Decimal = Field(
        gt=0,
        max_digits=14,
        decimal_places=2
    )

    observacao: str | None = Field(
        default=None,
        max_length=500
    )


class PagamentoResponse(BaseModel):
    model_config = ConfigDict(
        from_attributes=True
    )

    id: int
    conta_receber_id: int
    forma_pagamento: FormaPagamento
    valor: Decimal
    status: StatusPagamento
    data_pagamento: datetime
    observacao: str | None
    estornado_em: datetime | None
    motivo_estorno: str | None


class ContaReceberResponse(BaseModel):
    model_config = ConfigDict(
        from_attributes=True
    )

    id: int
    venda_id: int

    cliente_id: int | None
    nome_cliente: str | None

    valor_original: Decimal
    valor_recebido: Decimal
    saldo_pendente: Decimal

    data_vencimento: date | None
    status: StatusFinanceiro

    cancelado_em: datetime | None
    motivo_cancelamento: str | None

    pagamentos: list[PagamentoResponse]
