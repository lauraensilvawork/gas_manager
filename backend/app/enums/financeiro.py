
from enum import Enum


class StatusFinanceiro(str, Enum):

    PAGO = "PAGO"

    PENDENTE = "PENDENTE"

    PARCIALMENTE_PAGO = "PARCIALMENTE_PAGO"

    VENCIDO = "VENCIDO"

    CANCELADO = "CANCELADO"


class StatusPagamento(str, Enum):

    RECEBIDO = "RECEBIDO"

    ESTORNADO = "ESTORNADO"
