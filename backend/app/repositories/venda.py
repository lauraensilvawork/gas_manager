from datetime import datetime

from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.models.venda import Venda
from app.models.item_venda import ItemVenda
from app.models.cliente import Cliente


class VendaRepository:

    def __init__(self, db: Session):

        self.db = db

    def buscar_cliente(self, cliente_id: int):

        consulta = (
            select(Cliente)
            .where(Cliente.id == cliente_id)
            .with_for_update()
            .execution_options(populate_existing=True)
        )

        return self.db.scalar(consulta)

    def criar_venda(self, dados: dict):

        venda = Venda(**dados)

        self.db.add(venda)
        self.db.flush()

        return venda

    def criar_item(self, dados: dict):

        item = ItemVenda(**dados)

        self.db.add(item)
        self.db.flush()

        return item

    def buscar_por_id(self, venda_id: int):

        consulta = (
            select(Venda)
            .options(selectinload(Venda.itens))
            .where(Venda.id == venda_id)
            .execution_options(populate_existing=True)
        )

        return self.db.scalar(consulta)

    def listar(
        self,
        cliente_id: int | None = None,
        status: str | None = None,
        data_inicio: datetime | None = None,
        data_fim: datetime | None = None,
        limite: int = 50,
        offset: int = 0
    ):

        consulta = select(Venda).options(
            selectinload(Venda.itens)
        )

        if cliente_id is not None:

            consulta = consulta.where(
                Venda.cliente_id == cliente_id
            )

        if status is not None:

            consulta = consulta.where(
                Venda.status == status
            )

        if data_inicio is not None:

            consulta = consulta.where(
                Venda.data_venda >= data_inicio
            )

        if data_fim is not None:

            consulta = consulta.where(
                Venda.data_venda <= data_fim
            )

        consulta = (
            consulta
            .order_by(
                Venda.data_venda.desc(),
                Venda.id.desc()
            )
            .limit(limite)
            .offset(offset)
        )

        return self.db.scalars(consulta).all()