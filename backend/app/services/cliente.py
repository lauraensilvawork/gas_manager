from fastapi import HTTPException
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.repositories.cliente import ClienteRepository

from app.schemas.cliente import (
    ClienteCreate,
    ClienteUpdate
)


class ClienteService:

    def __init__(self, db: Session):
        self.db = db
        self.repository = ClienteRepository(db)

    def buscar(self, cliente_id: int):

        cliente = self.repository.buscar_por_id(
            cliente_id
        )

        if cliente is None:
            raise HTTPException(
                status_code=404,
                detail="Cliente não encontrado."
            )

        return cliente

    def listar(
        self,
        ativo: bool | None = None,
        busca: str | None = None,
        limite: int = 50,
        offset: int = 0
    ):

        return self.repository.listar(
            ativo=ativo,
            busca=busca,
            limite=limite,
            offset=offset
        )

    def verificar_cpf(
        self,
        cpf: str | None,
        cliente_id: int | None = None
    ):

        if cpf is None:
            return

        existente = self.repository.buscar_por_cpf(cpf)

        if existente and existente.id != cliente_id:
            raise HTTPException(
                status_code=409,
                detail="Já existe um cliente com este CPF."
            )

    def salvar(self, cliente):

        try:

            self.db.commit()
            self.db.refresh(cliente)

            return cliente

        except IntegrityError as erro:

            self.db.rollback()

            if getattr(
                erro.orig,
                "sqlstate",
                None
            ) == "23505":

                raise HTTPException(
                    status_code=409,
                    detail="Já existe um cliente com este CPF."
                ) from erro

            raise

        except Exception:

            self.db.rollback()

            raise

    def criar(self, dados: ClienteCreate):

        self.verificar_cpf(dados.cpf)

        cliente = self.repository.criar(
            dados.model_dump()
        )

        return self.salvar(cliente)

    def atualizar(
        self,
        cliente_id: int,
        dados: ClienteUpdate
    ):

        cliente = self.buscar(cliente_id)

        valores = dados.model_dump(
            exclude_unset=True
        )

        if "cpf" in valores:

            self.verificar_cpf(
                valores["cpf"],
                cliente_id=cliente_id
            )

        cliente = self.repository.atualizar(
            cliente,
            valores
        )

        return self.salvar(cliente)

    def alterar_situacao(
        self,
        cliente_id: int,
        ativo: bool
    ):

        cliente = self.buscar(cliente_id)

        cliente.ativo = ativo

        return self.salvar(cliente)