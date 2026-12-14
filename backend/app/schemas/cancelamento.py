
from datetime import date

from pydantic import BaseModel, ConfigDict, Field


class CancelamentoVendaCreate(BaseModel):
    model_config = ConfigDict(
        extra="forbid",
        str_strip_whitespace=True
    )

    motivo: str = Field(
        min_length=3,
        max_length=500
    )

    devolucao_confirmada: bool

    estorno_confirmado: bool = False


class EstornoPagamentoCreate(BaseModel):
    model_config = ConfigDict(
        extra="forbid",
        str_strip_whitespace=True
    )

    motivo: str = Field(
        min_length=3,
        max_length=500
    )

    estorno_confirmado: bool

    data_vencimento: date | None = None
