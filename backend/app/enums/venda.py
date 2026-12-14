from enum import Enum


class TipoVenda(str, Enum):

    COM_TROCA = "COM_TROCA"
    SEM_TROCA = "SEM_TROCA"


class StatusVenda(str, Enum):

    REALIZADA = "REALIZADA"
    CANCELADA = "CANCELADA"


class FormaPagamento(str, Enum):

    PIX = "PIX"
    DINHEIRO = "DINHEIRO"
    CARTAO_CREDITO = "CARTAO_CREDITO"
    CARTAO_DEBITO = "CARTAO_DEBITO" 