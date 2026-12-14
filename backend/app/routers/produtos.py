from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.schemas.produto import (
    ProdutoCreate,
    ProdutoUpdate,
    ProdutoResponse
)
from app.services.produto import ProdutoService


router = APIRouter(
    prefix="/produtos",
    tags=["Produtos"]
)


@router.post(
    "",
    response_model=ProdutoResponse,
    status_code=status.HTTP_201_CREATED
)
def criar_produto(
    dados: ProdutoCreate,
    db: Session = Depends(get_db)
):
    service = ProdutoService(db)
    return service.criar(dados)


@router.get(
    "",
    response_model=list[ProdutoResponse]
)
def listar_produtos(
    ativo: bool | None = None,
    busca: str | None = None,
    db: Session = Depends(get_db)
):
    service = ProdutoService(db)

    return service.listar(
        ativo=ativo,
        busca=busca
    )


@router.get(
    "/{produto_id}",
    response_model=ProdutoResponse
)
def buscar_produto(
    produto_id: int,
    db: Session = Depends(get_db)
):
    service = ProdutoService(db)
    return service.buscar(produto_id)


@router.patch(
    "/{produto_id}",
    response_model=ProdutoResponse
)
def atualizar_produto(
    produto_id: int,
    dados: ProdutoUpdate,
    db: Session = Depends(get_db)
):
    service = ProdutoService(db)

    return service.atualizar(
        produto_id,
        dados
    )


@router.patch(
    "/{produto_id}/inativar",
    response_model=ProdutoResponse
)
def inativar_produto(
    produto_id: int,
    db: Session = Depends(get_db)
):
    service = ProdutoService(db)

    return service.alterar_situacao(
        produto_id,
        ativo=False
    )


@router.patch(
    "/{produto_id}/ativar",
    response_model=ProdutoResponse
)
def ativar_produto(
    produto_id: int,
    db: Session = Depends(get_db)
):
    service = ProdutoService(db)

    return service.alterar_situacao(
        produto_id,
        ativo=True
    )