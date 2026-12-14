
from datetime import datetime, timezone

from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.enums.estoque import TipoMovimentacao
from app.enums.venda import TipoVenda, StatusVenda
from app.enums.financeiro import StatusPagamento

from app.models.venda import Venda
from app.models.pagamento import Pagamento

from app.schemas.cancelamento import (
    CancelamentoVendaCreate,
    EstornoPagamentoCreate
)

from app.services.estoque import EstoqueService
from app.services.financeiro import FinanceiroService


class CancelamentoService:

    def __init__(self, db: Session):
        self.db = db

        self.estoque_service = EstoqueService(db)
        self.financeiro_service = FinanceiroService(db)

        self.financeiro_repository = (
            self.financeiro_service.repository
        )

    # ==========================================
    # FUNCOES AUXILIARES
    # ==========================================

    def agora(self):
        return datetime.now(timezone.utc)

    def bloquear_venda(self, venda_id: int):
        consulta = (
            select(Venda)
            .where(Venda.id == venda_id)
            .with_for_update()
            .execution_options(populate_existing=True)
        )

        venda = self.db.scalar(consulta)

        if venda is None:
            raise HTTPException(
                status_code=404,
                detail="Venda não encontrada."
            )

        return venda

    def marcar_pagamento_estornado(
        self,
        pagamento,
        motivo: str,
        data_estorno: datetime
    ):
        pagamento.status = (
            StatusPagamento.ESTORNADO.value
        )

        pagamento.estornado_em = data_estorno
        pagamento.motivo_estorno = motivo

    # ==========================================
    # REVERSAO DO ESTOQUE
    # ==========================================

    def reverter_estoque(self, venda):

        itens = sorted(
            venda.itens,
            key=lambda item: (
                item.produto_id,
                item.id
            )
        )

        produtos_bloqueados = {}

        for produto_id in sorted({
            item.produto_id
            for item in itens
        }):
            self.estoque_service.validar_produto(
                produto_id,
                exigir_ativo=False
            )

            estoque = (
                self.estoque_service
                .obter_estoque_bloqueado(produto_id)
            )

            produtos_bloqueados[produto_id] = estoque

        for item in itens:

            estoque = produtos_bloqueados[
                item.produto_id
            ]

            if item.tipo_venda == TipoVenda.COM_TROCA.value:

                tipo = (
                    TipoMovimentacao
                    .CANCELAMENTO_COM_TROCA
                )

                variacao_vazios = -item.quantidade

            else:

                tipo = (
                    TipoMovimentacao
                    .CANCELAMENTO_SEM_TROCA
                )

                variacao_vazios = 0

            self.estoque_service.aplicar_movimentacao(
                estoque=estoque,
                tipo=tipo,
                variacao_cheios=item.quantidade,
                variacao_vazios=variacao_vazios,
                item_venda_id=item.id,
                observacao=(
                    f"Cancelamento da venda #{venda.id}."
                )
            )

    # ==========================================
    # CANCELAMENTO DE VENDA
    # ==========================================

    def cancelar_venda(
        self,
        venda_id: int,
        dados: CancelamentoVendaCreate
    ):
        try:

            conta = (
                self.financeiro_repository
                .buscar_por_venda(venda_id)
            )

            if conta is None:
                self.bloquear_venda(venda_id)

                raise HTTPException(
                    status_code=409,
                    detail=(
                        "A venda não possui "
                        "registro financeiro."
                    )
                )

            conta = (
                self.financeiro_repository
                .buscar_conta(
                    conta.id,
                    bloquear=True
                )
            )

            venda = self.bloquear_venda(venda_id)

            if (
                venda.status == StatusVenda.CANCELADA.value
                or conta.cancelado_em is not None
            ):
                raise HTTPException(
                    status_code=409,
                    detail="A venda já está cancelada."
                )

            if not dados.devolucao_confirmada:
                raise HTTPException(
                    status_code=422,
                    detail=(
                        "Confirme a devolução dos produtos."
                    )
                )

            pagamentos = (
                self.financeiro_repository
                .listar_pagamentos(conta.id)
            )

            pagamentos_validos = [
                pagamento
                for pagamento in pagamentos
                if pagamento.status
                == StatusPagamento.RECEBIDO.value
            ]

            if (
                pagamentos_validos
                and not dados.estorno_confirmado
            ):
                raise HTTPException(
                    status_code=422,
                    detail=(
                        "Confirme a devolução dos "
                        "valores recebidos."
                    )
                )

            data_cancelamento = self.agora()

            # Reverter as movimentacoes de estoque.
            self.reverter_estoque(venda)

            # Estornar pagamentos validos.
            for pagamento in pagamentos_validos:

                self.marcar_pagamento_estornado(
                    pagamento=pagamento,
                    motivo=dados.motivo,
                    data_estorno=data_cancelamento
                )

            # Cancelar a conta financeira.
            conta.cancelado_em = data_cancelamento

            conta.motivo_cancelamento = (
                dados.motivo
            )

            # Cancelar a venda.
            venda.status = StatusVenda.CANCELADA.value

            venda.cancelado_em = data_cancelamento

            venda.motivo_cancelamento = dados.motivo

            self.db.flush()

            resposta = (
                self.financeiro_service
                .consultar_venda(venda_id)
            )

            self.db.commit()

            return resposta

        except Exception:
            self.db.rollback()
            raise

    # ==========================================
    # ESTORNO INDIVIDUAL DE PAGAMENTO
    # ==========================================

    def estornar_pagamento(
        self,
        pagamento_id: int,
        dados: EstornoPagamentoCreate
    ):
        try:

            pagamento = self.db.get(
                Pagamento,
                pagamento_id
            )

            if pagamento is None:
                raise HTTPException(
                    status_code=404,
                    detail="Pagamento não encontrado."
                )

            conta = (
                self.financeiro_repository
                .buscar_conta(
                    pagamento.conta_receber_id,
                    bloquear=True
                )
            )

            consulta = (
                select(Pagamento)
                .where(Pagamento.id == pagamento_id)
                .with_for_update()
                .execution_options(
                    populate_existing=True
                )
            )

            pagamento = self.db.scalar(consulta)

            venda = self.bloquear_venda(
                conta.venda_id
            )

            if conta.cancelado_em is not None:

                raise HTTPException(
                    status_code=409,
                    detail="A conta está cancelada."
                )

            if venda.status == StatusVenda.CANCELADA.value:

                raise HTTPException(
                    status_code=409,
                    detail="A venda está cancelada."
                )

            if (
                pagamento.status
                == StatusPagamento.ESTORNADO.value
            ):
                raise HTTPException(
                    status_code=409,
                    detail="O pagamento já foi estornado."
                )

            if not dados.estorno_confirmado:

                raise HTTPException(
                    status_code=422,
                    detail=(
                        "Confirme a devolução financeira "
                        "ou a correção do recebimento."
                    )
                )

            if venda.cliente_id is None:

                raise HTTPException(
                    status_code=409,
                    detail=(
                        "Não é possível gerar saldo "
                        "pendente para consumidor "
                        "não identificado."
                    )
                )

            vencimento = (
                dados.data_vencimento
                or conta.data_vencimento
            )

            if vencimento is None:

                raise HTTPException(
                    status_code=422,
                    detail=(
                        "Informe a data de vencimento "
                        "do saldo reaberto."
                    )
                )

            if (
                dados.data_vencimento is not None
                and dados.data_vencimento
                < self.financeiro_service.data_atual()
            ):
                raise HTTPException(
                    status_code=422,
                    detail="Data de vencimento inválida."
                )

            conta.data_vencimento = vencimento

            self.marcar_pagamento_estornado(
                pagamento=pagamento,
                motivo=dados.motivo,
                data_estorno=self.agora()
            )

            self.db.flush()

            resposta = (
                self.financeiro_service
                .formatar_conta(conta)
            )

            self.db.commit()

            return resposta

        except Exception:
            self.db.rollback()
            raise
