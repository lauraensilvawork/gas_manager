from fastapi import (
    APIRouter,
    Depends,
    Query,
    status
)

from sqlalchemy.orm import Session

from app.db.session import get_db
from app.enums.estoque import TipoMovimentacao

from app.schemas.estoque import (
    EstoqueInicial,
    ReabastecimentoCreate,
    AquisicaoVasilhame,
    RetiradaVasilhame,
    AjusteInventario,
    EstoqueResponse,
    MovimentacaoResponse
)

from app.services.estoque import EstoqueService


router = APIRouter(
    prefix="/estoque",
    tags=["Estoque"]
)


@router.get(
    "",
    response_model=list[EstoqueResponse]
)
def listar_estoque(
    db: Session = Depends(get_db)
):

    return EstoqueService(db).listar()


@router.get(
    "/movimentacoes",
    response_model=list[MovimentacaoResponse]
)
def listar_movimentacoes(
    produto_id: int | None = Query(
        default=None,
        gt=0
    ),
    tipo: TipoMovimentacao | None = None,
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

    return EstoqueService(db).listar_movimentacoes(
        produto_id=produto_id,
        tipo=tipo,
        limite=limite,
        offset=offset
    )


@router.get(
    "/{produto_id}",
    response_model=EstoqueResponse
)
def buscar_estoque(
    produto_id: int,
    db: Session = Depends(get_db)
):

    return EstoqueService(db).buscar(produto_id)


@router.post(
    "/inicializar",
    response_model=MovimentacaoResponse,
    status_code=status.HTTP_201_CREATED
)
def inicializar_estoque(
    dados: EstoqueInicial,
    db: Session = Depends(get_db)
):

    return EstoqueService(db).inicializar(dados)


@router.post(
    "/reabastecer",
    response_model=MovimentacaoResponse,
    status_code=status.HTTP_201_CREATED
)
def reabastecer_estoque(
    dados: ReabastecimentoCreate,
    db: Session = Depends(get_db)
):

    return EstoqueService(db).reabastecer(dados)


@router.post(
    "/adquirir",
    response_model=MovimentacaoResponse,
    status_code=status.HTTP_201_CREATED
)
def adquirir_vasilhame(
    dados: AquisicaoVasilhame,
    db: Session = Depends(get_db)
):

    return EstoqueService(db).adquirir(dados)


@router.post(
    "/retirar",
    response_model=MovimentacaoResponse,
    status_code=status.HTTP_201_CREATED
)
def retirar_vasilhame(
    dados: RetiradaVasilhame,
    db: Session = Depends(get_db)
):

    return EstoqueService(db).retirar(dados)


@router.post(
    "/ajustar",
    response_model=MovimentacaoResponse,
    status_code=status.HTTP_201_CREATED
)
def ajustar_inventario(
    dados: AjusteInventario,
    db: Session = Depends(get_db)
):

    return EstoqueService(db).ajustar(dados)