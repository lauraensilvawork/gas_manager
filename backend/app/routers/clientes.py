from fastapi import (
    APIRouter,
    Depends,
    Query,
    status
)

from sqlalchemy.orm import Session

from app.db.session import get_db

from app.schemas.cliente import (
    ClienteCreate,
    ClienteUpdate,
    ClienteResponse
)

from app.services.cliente import ClienteService


router = APIRouter(
    prefix="/clientes",
    tags=["Clientes"]
)


@router.post(
    "",
    response_model=ClienteResponse,
    status_code=status.HTTP_201_CREATED
)
def criar_cliente(
    dados: ClienteCreate,
    db: Session = Depends(get_db)
):

    return ClienteService(db).criar(dados)


@router.get(
    "",
    response_model=list[ClienteResponse]
)
def listar_clientes(
    ativo: bool | None = None,
    busca: str | None = Query(
        default=None,
        max_length=150
    ),
    limite: int = Query(
        default=50,
        ge=1,
        le=100
    ),
    offset: int = Query(
        default=0,
        ge=0
    ),
    db: Session = Depends(get_db)
):

    return ClienteService(db).listar(
        ativo=ativo,
        busca=busca,
        limite=limite,
        offset=offset
    )


@router.get(
    "/{cliente_id}",
    response_model=ClienteResponse
)
def buscar_cliente(
    cliente_id: int,
    db: Session = Depends(get_db)
):

    return ClienteService(db).buscar(
        cliente_id
    )


@router.patch(
    "/{cliente_id}",
    response_model=ClienteResponse
)
def atualizar_cliente(
    cliente_id: int,
    dados: ClienteUpdate,
    db: Session = Depends(get_db)
):

    return ClienteService(db).atualizar(
        cliente_id,
        dados
    )


@router.patch(
    "/{cliente_id}/inativar",
    response_model=ClienteResponse
)
def inativar_cliente(
    cliente_id: int,
    db: Session = Depends(get_db)
):

    return ClienteService(db).alterar_situacao(
        cliente_id,
        ativo=False
    )


@router.patch(
    "/{cliente_id}/ativar",
    response_model=ClienteResponse
)
def ativar_cliente(
    cliente_id: int,
    db: Session = Depends(get_db)
):

    return ClienteService(db).alterar_situacao(
        cliente_id,
        ativo=True
    )