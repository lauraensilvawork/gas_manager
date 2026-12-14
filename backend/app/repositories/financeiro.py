
from decimal import Decimal

from sqlalchemy import select, func
from sqlalchemy.orm import Session

from app.models.conta_receber import ContaReceber
from app.models.pagamento import Pagamento
from app.models.venda import Venda
from app.models.cliente import Cliente

from app.enums.financeiro import StatusPagamento


class FinanceiroRepository:

    def __init__(self, db: Session):
        self.db = db

    def criar_conta(self, dados: dict):
        conta = ContaReceber(**dados)

        self.db.add(conta)
        self.db.flush()

        return conta

    def criar_pagamento(self, dados: dict):
        pagamento = Pagamento(**dados)

        self.db.add(pagamento)
        self.db.flush()

        return pagamento

    def buscar_conta(
        self,
        conta_id: int,
        bloquear: bool = False
    ):
        consulta = select(ContaReceber).where(
            ContaReceber.id == conta_id
        )

        if bloquear:
            consulta = (
                consulta
                .with_for_update()
                .execution_options(
                    populate_existing=True
                )
            )

        return self.db.scalar(consulta)

    def buscar_por_venda(self, venda_id: int):
        consulta = select(ContaReceber).where(
            ContaReceber.venda_id == venda_id
        )

        return self.db.scalar(consulta)

    def buscar_venda(self, venda_id: int):
        return self.db.get(Venda, venda_id)

    def buscar_cliente(self, cliente_id: int):
        return self.db.get(Cliente, cliente_id)

    def listar_pagamentos(self, conta_id: int):
        consulta = (
            select(Pagamento)
            .where(
                Pagamento.conta_receber_id == conta_id
            )
            .order_by(Pagamento.id)
        )

        return self.db.scalars(consulta).all()

    def total_recebido(self, conta_id: int):
        consulta = select(
            func.coalesce(
                func.sum(Pagamento.valor),
                Decimal("0.00")
            )
        ).where(
            Pagamento.conta_receber_id == conta_id,
            Pagamento.status
            == StatusPagamento.RECEBIDO.value
        )

        return self.db.scalar(consulta)

    def listar_contas(
        self,
        cliente_id: int | None = None
    ):
        consulta = (
            select(ContaReceber)
            .join(
                Venda,
                Venda.id == ContaReceber.venda_id
            )
        )

        if cliente_id is not None:
            consulta = consulta.where(
                Venda.cliente_id == cliente_id
            )

        consulta = consulta.order_by(
            ContaReceber.criado_em.desc(),
            ContaReceber.id.desc()
        )

        return self.db.scalars(consulta).all()
