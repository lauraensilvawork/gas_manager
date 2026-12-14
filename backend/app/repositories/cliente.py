from sqlalchemy import select, or_
from sqlalchemy.orm import Session

from app.models.cliente import Cliente
from app.utils.validators import somente_numeros


class ClienteRepository:

    def __init__(self, db: Session):
        self.db = db

    def buscar_por_id(self, cliente_id: int):
        return self.db.get(Cliente, cliente_id)

    def buscar_por_cpf(self, cpf: str):

        consulta = select(Cliente).where(
            Cliente.cpf == cpf
        )

        return self.db.scalar(consulta)

    def listar(
        self,
        ativo: bool | None = None,
        busca: str | None = None,
        limite: int = 50,
        offset: int = 0
    ):

        consulta = select(Cliente)

        if ativo is not None:
            consulta = consulta.where(
                Cliente.ativo == ativo
            )

        if busca:

            busca = busca.strip()

            if busca:

                filtros = [
                    Cliente.nome.ilike(
                        f"%{busca}%"
                    )
                ]

                numeros = somente_numeros(busca)

                if numeros:
                    filtros.extend([
                        Cliente.telefone.contains(numeros),
                        Cliente.cpf.contains(numeros)
                    ])

                consulta = consulta.where(
                    or_(*filtros)
                )

        consulta = (
            consulta
            .order_by(Cliente.nome, Cliente.id)
            .limit(limite)
            .offset(offset)
        )

        return self.db.scalars(consulta).all()

    def criar(self, dados: dict):

        cliente = Cliente(**dados)

        self.db.add(cliente)

        return cliente

    def atualizar(
        self,
        cliente: Cliente,
        dados: dict
    ):

        for campo, valor in dados.items():
            setattr(cliente, campo, valor)

        return cliente