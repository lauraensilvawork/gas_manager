
from fastapi import APIRouter, Depends

from sqlalchemy.orm import Session

from app.db.session import get_db

from app.schemas.cancelamento import (
    CancelamentoVendaCreate,
    EstornoPagamentoCreate
)

from app.schemas.venda import VendaCompletaResponse

from app.schemas.financeiro import (
    ContaReceberResponse
)

from app.services.cancelamento import (
    CancelamentoService
)


router = APIRouter(
    tags=["Cancelamentos e estornos"]
)


@router.post(
    "/vendas/{venda_id}/cancelar",
    response_model=VendaCompletaResponse
)
def cancelar_venda(
    venda_id: int,
    dados: CancelamentoVendaCreate,
    db: Session = Depends(get_db)
):
    return CancelamentoService(db).cancelar_venda(
        venda_id,
        dados
    )


@router.post(
    "/financeiro/pagamentos/{pagamento_id}/estornar",
    response_model=ContaReceberResponse
)
def estornar_pagamento(
    pagamento_id: int,
    dados: EstornoPagamentoCreate,
    db: Session = Depends(get_db)
):
    return CancelamentoService(db).estornar_pagamento(
        pagamento_id,
        dados
    )
