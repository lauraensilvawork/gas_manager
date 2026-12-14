from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.produto import Produto
from app.models.estoque import Estoque
from app.models.movimentacao_estoque import (
    MovimentacaoEstoque
)


class EstoqueRepository:

    def __init__(self, db: Session):
        self.db = db

    def buscar_produto(
        self,
        produto_id: int,
        bloquear: bool = False
    ):

        consulta = select(Produto).where(
            Produto.id == produto_id
        )

        if bloquear:
            consulta = (
                consulta
                .with_for_update()
                .execution_options(populate_existing=True)
            )

        return self.db.scalar(consulta)

    def buscar_estoque(
        self,
        produto_id: int,
        bloquear: bool = False
    ):

        consulta = select(Estoque).where(
            Estoque.produto_id == produto_id
        )

        if bloquear:
            consulta = (
                consulta
                .with_for_update()
                .execution_options(populate_existing=True)
            )

        return self.db.scalar(consulta)

    def criar_estoque(self, produto_id: int):

        estoque = Estoque(
            produto_id=produto_id,
            quantidade_cheios=0,
            quantidade_vazios=0,
            inicializado=False
        )

        self.db.add(estoque)
        self.db.flush()

        return estoque

    def listar(self, produto_id: int | None = None):

        consulta = (
            select(Produto, Estoque)
            .outerjoin(
                Estoque,
                Estoque.produto_id == Produto.id
            )
        )

        if produto_id is not None:

            consulta = consulta.where(
                Produto.id == produto_id
            )

        consulta = consulta.order_by(
            Produto.categoria.desc(),
            Produto.codigo
        )

        return self.db.execute(consulta).all()

    def registrar_movimentacao(self, dados: dict):

        movimentacao = MovimentacaoEstoque(
            **dados
        )

        self.db.add(movimentacao)
        self.db.flush()

        return movimentacao

    def listar_movimentacoes(
        self,
        produto_id: int | None = None,
        tipo: str | None = None,
        limite: int = 50,
        offset: int = 0
    ):

        consulta = select(MovimentacaoEstoque)

        if produto_id is not None:

            consulta = consulta.where(
                MovimentacaoEstoque.produto_id
                == produto_id
            )

        if tipo is not None:

            consulta = consulta.where(
                MovimentacaoEstoque.tipo == tipo
            )

        consulta = (
            consulta
            .order_by(
                MovimentacaoEstoque.criado_em.desc(),
                MovimentacaoEstoque.id.desc()
            )
            .limit(limite)
            .offset(offset)
        )

        return self.db.scalars(consulta).all()