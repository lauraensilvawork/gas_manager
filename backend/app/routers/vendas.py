
from datetime import datetime

from fastapi import (
    APIRouter,
    Depends,
    HTTPException,
    Query,
    status
)

from sqlalchemy.orm import Session

from app.db.session import get_db
from app.enums.venda import StatusVenda

from app.schemas.venda import (
    VendaCompletaCreate,
    VendaCompletaResponse,
    VendaResponse
)

from app.services.venda import VendaService
from app.services.financeiro import FinanceiroService


router = APIRouter(
    prefix="/vendas",
    tags=["Vendas"]
)


@router.post(
    "",
    response_model=VendaCompletaResponse,
    status_code=status.HTTP_201_CREATED
)
def registrar_venda(
    dados: VendaCompletaCreate,
    db: Session = Depends(get_db)
):
    return FinanceiroService(db).registrar_venda(
        dados
    )


@router.get(
    "",
    response_model=list[VendaResponse]
)
def listar_vendas(
    cliente_id: int | None = Query(
        default=None,
        gt=0
    ),
    status: StatusVenda | None = None,
    data_inicio: datetime | None = None,
    data_fim: datetime | None = None,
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
    for data in (data_inicio, data_fim):
        if data is not None and data.utcoffset() is None:
            raise HTTPException(
                status_code=422,
                detail=(
                    "Informe as datas com fuso horário."
                )
            )

    if (
        data_inicio is not None
        and data_fim is not None
        and data_inicio > data_fim
    ):
        raise HTTPException(
            status_code=422,
            detail="Período de consulta inválido."
        )

    return VendaService(db).listar(
        cliente_id=cliente_id,
        status=status,
        data_inicio=data_inicio,
        data_fim=data_fim,
        limite=limite,
        offset=offset
    )


@router.get(
    "/{venda_id}",
    response_model=VendaCompletaResponse
)
def consultar_venda(
    venda_id: int,
    db: Session = Depends(get_db)
):
    return FinanceiroService(db).consultar_venda(
        venda_id
    )
