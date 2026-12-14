from fastapi import HTTPException
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.repositories.produto import ProdutoRepository
from app.schemas.produto import ProdutoCreate, ProdutoUpdate


class ProdutoService:

    def __init__(self, db: Session):
        self.db = db
        self.repository = ProdutoRepository(db)

    def buscar(self, produto_id: int):
        produto = self.repository.buscar_por_id(produto_id)

        if produto is None:
            raise HTTPException(
                status_code=404,
                detail="Produto não encontrado."
            )

        return produto

    def listar(
        self,
        ativo: bool | None = None,
        busca: str | None = None
    ):
        return self.repository.listar(
            ativo=ativo,
            busca=busca
        )

    def criar(self, dados: ProdutoCreate):
        existente = self.repository.buscar_por_codigo(
            dados.codigo
        )

        if existente:
            raise HTTPException(
                status_code=409,
                detail="Já existe um produto com este código."
            )

        try:
            produto = self.repository.criar(
                dados.model_dump()
            )

            self.db.commit()
            self.db.refresh(produto)

            return produto

        except IntegrityError as erro:
            self.db.rollback()

            if getattr(erro.orig, "sqlstate", None) == "23505":
                raise HTTPException(
                    status_code=409,
                    detail="Já existe um produto com este código."
                ) from erro

            raise

    def atualizar(
        self,
        produto_id: int,
        dados: ProdutoUpdate
    ):
        produto = self.buscar(produto_id)

        valores = dados.model_dump(exclude_unset=True)

        try:
            produto = self.repository.atualizar(
                produto,
                valores
            )

            self.db.commit()
            self.db.refresh(produto)

            return produto

        except Exception:
            self.db.rollback()
            raise

    def alterar_situacao(
        self,
        produto_id: int,
        ativo: bool
    ):
        produto = self.buscar(produto_id)

        try:
            produto.ativo = ativo

            self.db.commit()
            self.db.refresh(produto)

            return produto

        except Exception:
            self.db.rollback()
            raise