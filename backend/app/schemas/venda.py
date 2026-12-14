
from datetime import date, datetime
from decimal import Decimal

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    model_validator
)

from app.enums.venda import TipoVenda, StatusVenda

from app.schemas.financeiro import (
    PagamentoCreate,
    ContaReceberResponse
)


class ItemVendaCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    produto_id: int = Field(gt=0)

    quantidade: int = Field(
        gt=0,
        le=100000,
        strict=True
    )

    tipo_venda: TipoVenda

    valor_unitario: Decimal = Field(
        ge=0,
        max_digits=12,
        decimal_places=2
    )

    valor_vasilhame: Decimal = Field(
        default=Decimal("0.00"),
        ge=0,
        max_digits=12,
        decimal_places=2
    )

    @model_validator(mode="after")
    def validar_item(self):
        if (
            self.tipo_venda == TipoVenda.COM_TROCA
            and self.valor_vasilhame != 0
        ):
            raise ValueError(
                "Venda com troca não deve cobrar o vasilhame."
            )

        if self.valor_unitario + self.valor_vasilhame <= 0:
            raise ValueError(
                "O valor do item deve ser maior que zero."
            )

        return self

    @property
    def valor_total(self) -> Decimal:
        return self.quantidade * (
            self.valor_unitario
            + self.valor_vasilhame
        )


class VendaCreate(BaseModel):
    model_config = ConfigDict(
        extra="forbid",
        str_strip_whitespace=True
    )

    cliente_id: int | None = Field(
        default=None,
        gt=0
    )

    itens: list[ItemVendaCreate] = Field(
        min_length=1,
        max_length=100
    )

    observacao: str | None = Field(
        default=None,
        max_length=500
    )


class VendaCompletaCreate(VendaCreate):

    pagamentos: list[PagamentoCreate] = Field(
        default_factory=list,
        max_length=20
    )

    data_vencimento: date | None = None


class ItemVendaResponse(BaseModel):
    model_config = ConfigDict(
        from_attributes=True
    )

    id: int
    produto_id: int
    tipo_venda: TipoVenda
    quantidade: int
    valor_unitario: Decimal
    valor_vasilhame: Decimal
    valor_total: Decimal


class VendaResponse(BaseModel):
    model_config = ConfigDict(
        from_attributes=True
    )

    id: int
    cliente_id: int | None

    valor_total: Decimal
    status: StatusVenda

    observacao: str | None

    data_venda: datetime

    cancelado_em: datetime | None
    motivo_cancelamento: str | None

    itens: list[ItemVendaResponse]


class VendaCompletaResponse(BaseModel):

    venda: VendaResponse
    financeiro: ContaReceberResponse
