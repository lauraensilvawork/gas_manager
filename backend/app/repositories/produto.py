from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.produto import Produto


class ProdutoRepository:

    def __init__(self, db: Session):
        self.db = db

    def buscar_por_id(self, produto_id: int):
        return self.db.get(Produto, produto_id)

    def buscar_por_codigo(self, codigo: str):
        consulta = select(Produto).where(
            Produto.codigo == codigo
        )

        return self.db.scalar(consulta)

    def listar(
        self,
        ativo: bool | None = None,
        busca: str | None = None
    ):
        consulta = select(Produto)

        if ativo is not None:
            consulta = consulta.where(
                Produto.ativo == ativo
            )

        if busca:
            consulta = consulta.where(
                Produto.nome.ilike(f"%{busca}%")
                | Produto.codigo.ilike(f"%{busca}%")
            )

        consulta = consulta.order_by(Produto.nome)

        return self.db.scalars(consulta).all()

    def criar(self, dados: dict):
        produto = Produto(**dados)

        self.db.add(produto)

        return produto

    def atualizar(self, produto: Produto, dados: dict):
        for campo, valor in dados.items():
            setattr(produto, campo, valor)

        return produto