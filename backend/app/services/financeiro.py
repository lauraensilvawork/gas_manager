
from datetime import datetime
from decimal import Decimal
from zoneinfo import ZoneInfo

from fastapi import HTTPException
from sqlalchemy.orm import Session

from app.enums.financeiro import (
    StatusFinanceiro,
    StatusPagamento
)

from app.enums.venda import StatusVenda

from app.repositories.financeiro import (
    FinanceiroRepository
)

from app.schemas.financeiro import (
    PagamentoCreate,
    ContaReceberResponse
)

from app.schemas.venda import (
    VendaCompletaCreate,
    VendaCompletaResponse,
    VendaResponse
)

from app.services.venda import VendaService


class FinanceiroService:

    def __init__(self, db: Session):
        self.db = db
        self.repository = FinanceiroRepository(db)
        self.venda_service = VendaService(db)

    def data_atual(self):
        return datetime.now(
            ZoneInfo("America/Sao_Paulo")
        ).date()

    # ==========================================
    # SITUACAO FINANCEIRA
    # ==========================================

    def calcular_status(
        self,
        conta,
        valor_recebido
    ):
        if conta.cancelado_em is not None:
            return StatusFinanceiro.CANCELADO

        saldo = (
            conta.valor_original
            - valor_recebido
        )

        if saldo == 0:
            return StatusFinanceiro.PAGO

        if (
            conta.data_vencimento is not None
            and conta.data_vencimento < self.data_atual()
        ):
            return StatusFinanceiro.VENCIDO

        if valor_recebido > 0:
            return StatusFinanceiro.PARCIALMENTE_PAGO

        return StatusFinanceiro.PENDENTE

    # ==========================================
    # FORMATACAO
    # ==========================================

    def formatar_conta(self, conta):
        venda = self.repository.buscar_venda(
            conta.venda_id
        )

        cliente = None

        if venda.cliente_id is not None:
            cliente = self.repository.buscar_cliente(
                venda.cliente_id
            )

        pagamentos = (
            self.repository.listar_pagamentos(
                conta.id
            )
        )

        valor_recebido = sum(
            (
                pagamento.valor
                for pagamento in pagamentos
                if pagamento.status
                == StatusPagamento.RECEBIDO.value
            ),
            Decimal("0.00")
        )

        saldo_pendente = (
            conta.valor_original
            - valor_recebido
        )

        status = self.calcular_status(
            conta,
            valor_recebido
        )

        if status == StatusFinanceiro.CANCELADO:
            saldo_pendente = Decimal("0.00")

        return ContaReceberResponse(
            id=conta.id,
            venda_id=conta.venda_id,
            cliente_id=venda.cliente_id,
            nome_cliente=(
                cliente.nome
                if cliente else None
            ),
            valor_original=conta.valor_original,
            valor_recebido=valor_recebido,
            saldo_pendente=saldo_pendente,
            data_vencimento=conta.data_vencimento,
            status=status,
            cancelado_em=conta.cancelado_em,
            motivo_cancelamento=(
                conta.motivo_cancelamento
            ),
            pagamentos=pagamentos
        )

    # ==========================================
    # REGISTRO DE VENDA COMPLETA
    # ==========================================

    def registrar_venda(
        self,
        dados: VendaCompletaCreate
    ):
        try:
            valor_total = (
                self.venda_service.calcular_total(
                    dados.itens
                )
            )

            valor_recebido = sum(
                (
                    pagamento.valor
                    for pagamento in dados.pagamentos
                ),
                Decimal("0.00")
            )

            if valor_recebido > valor_total:
                raise HTTPException(
                    status_code=422,
                    detail=(
                        "O valor recebido não pode "
                        "ser superior ao total da venda."
                    )
                )

            saldo_pendente = (
                valor_total - valor_recebido
            )

            if saldo_pendente > 0:

                if dados.cliente_id is None:
                    raise HTTPException(
                        status_code=422,
                        detail=(
                            "Informe um cliente para "
                            "vendas com saldo pendente."
                        )
                    )

                if dados.data_vencimento is None:
                    raise HTTPException(
                        status_code=422,
                        detail=(
                            "Informe a data de vencimento."
                        )
                    )

                if dados.data_vencimento < self.data_atual():
                    raise HTTPException(
                        status_code=422,
                        detail=(
                            "A data de vencimento não "
                            "pode ser anterior à data atual."
                        )
                    )

            venda = self.venda_service.registrar(
                dados
            )

            conta = self.repository.criar_conta({
                "venda_id": venda.id,
                "valor_original": valor_total,
                "data_vencimento": (
                    dados.data_vencimento
                    if saldo_pendente > 0
                    else None
                )
            })

            for pagamento in dados.pagamentos:

                self.repository.criar_pagamento({
                    "conta_receber_id": conta.id,
                    "forma_pagamento": (
                        pagamento.forma_pagamento.value
                    ),
                    "valor": pagamento.valor,
                    "status": (
                        StatusPagamento.RECEBIDO.value
                    ),
                    "observacao": pagamento.observacao
                })

            resposta = VendaCompletaResponse(
                venda=VendaResponse.model_validate(
                    venda
                ),
                financeiro=self.formatar_conta(
                    conta
                )
            )

            self.db.commit()

            return resposta

        except Exception:
            self.db.rollback()
            raise

    # ==========================================
    # CONSULTAS
    # ==========================================

    def buscar(self, conta_id: int):
        conta = self.repository.buscar_conta(
            conta_id
        )

        if conta is None:
            raise HTTPException(
                status_code=404,
                detail="Conta a receber não encontrada."
            )

        return self.formatar_conta(conta)

    def buscar_por_venda(self, venda_id: int):
        conta = self.repository.buscar_por_venda(
            venda_id
        )

        if conta is None:
            raise HTTPException(
                status_code=404,
                detail="Registro financeiro não encontrado."
            )

        return self.formatar_conta(conta)

    def consultar_venda(self, venda_id: int):
        venda = self.venda_service.buscar(
            venda_id
        )

        financeiro = self.buscar_por_venda(
            venda_id
        )

        return VendaCompletaResponse(
            venda=VendaResponse.model_validate(
                venda
            ),
            financeiro=financeiro
        )

    def listar(
        self,
        cliente_id: int | None = None,
        status: StatusFinanceiro | None = None,
        somente_pendentes: bool = False,
        limite: int = 50,
        offset: int = 0
    ):
        contas = self.repository.listar_contas(
            cliente_id=cliente_id
        )

        resultado = []

        for conta in contas:
            dados = self.formatar_conta(conta)

            if (
                status is not None
                and dados.status != status
            ):
                continue

            if (
                somente_pendentes
                and dados.saldo_pendente <= 0
            ):
                continue

            resultado.append(dados)

        return resultado[offset:offset + limite]

    # ==========================================
    # RECEBIMENTO POSTERIOR
    # ==========================================

    def registrar_pagamento(
        self,
        conta_id: int,
        dados: PagamentoCreate
    ):
        try:
            conta = self.repository.buscar_conta(
                conta_id,
                bloquear=True
            )

            if conta is None:
                raise HTTPException(
                    status_code=404,
                    detail=(
                        "Conta a receber não encontrada."
                    )
                )

            venda = self.repository.buscar_venda(
                conta.venda_id
            )

            if (
                conta.cancelado_em is not None
                or venda.status
                == StatusVenda.CANCELADA.value
            ):
                raise HTTPException(
                    status_code=409,
                    detail=(
                        "Não é possível receber "
                        "uma conta cancelada."
                    )
                )

            valor_recebido = (
                self.repository.total_recebido(
                    conta.id
                )
            )

            saldo_pendente = (
                conta.valor_original
                - valor_recebido
            )

            if saldo_pendente <= 0:
                raise HTTPException(
                    status_code=409,
                    detail="A conta já está quitada."
                )

            if dados.valor > saldo_pendente:
                raise HTTPException(
                    status_code=422,
                    detail=(
                        "O pagamento é superior "
                        "ao saldo pendente."
                    )
                )

            self.repository.criar_pagamento({
                "conta_receber_id": conta.id,
                "forma_pagamento": (
                    dados.forma_pagamento.value
                ),
                "valor": dados.valor,
                "status": StatusPagamento.RECEBIDO.value,
                "observacao": dados.observacao
            })

            resposta = self.formatar_conta(
                conta
            )

            self.db.commit()

            return resposta

        except Exception:
            self.db.rollback()
            raise
