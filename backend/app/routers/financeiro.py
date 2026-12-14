
from fastapi import (
    APIRouter,
    Depends,
    Query,
    status
)

from sqlalchemy.orm import Session

from app.db.session import get_db

from app.enums.financeiro import StatusFinanceiro

from app.schemas.financeiro import (
    ContaReceberResponse,
    PagamentoCreate
)

from app.services.financeiro import FinanceiroService


router = APIRouter(
    prefix="/financeiro",
    tags=["Financeiro"]
)


@router.get(
    "/contas",
    response_model=list[ContaReceberResponse]
)
def listar_contas(
    cliente_id: int | None = Query(
        default=None,
        gt=0
    ),
    status: StatusFinanceiro | None = None,
    somente_pendentes: bool = False,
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
    return FinanceiroService(db).listar(
        cliente_id=cliente_id,
        status=status,
        somente_pendentes=somente_pendentes,
        limite=limite,
        offset=offset
    )


@router.get(
    "/contas/{conta_id}",
    response_model=ContaReceberResponse
)
def consultar_conta(
    conta_id: int,
    db: Session = Depends(get_db)
):
    return FinanceiroService(db).buscar(
        conta_id
    )


@router.post(
    "/contas/{conta_id}/pagamentos",
    response_model=ContaReceberResponse,
    status_code=status.HTTP_201_CREATED
)
def registrar_pagamento(
    conta_id: int,
    dados: PagamentoCreate,
    db: Session = Depends(get_db)
):
    return FinanceiroService(db).registrar_pagamento(
        conta_id,
        dados
    )
