from decimal import Decimal

from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from app.db.session import SessionLocal
from app.models.produto import Produto


PRODUTOS_INICIAIS = [
    {
        "codigo": "P13",
        "nome": "Gás de cozinha P13",
        "categoria": "GAS"
    },
    {
        "codigo": "P20",
        "nome": "Gás P20",
        "categoria": "GAS"
    },
    {
        "codigo": "P45",
        "nome": "Gás P45",
        "categoria": "GAS"
    },
    {
        "codigo": "AGUA20",
        "nome": "Água mineral 20 litros",
        "categoria": "AGUA"
    }
]


def popular_produtos(db: Session) -> dict:

    inseridos = 0
    ignorados = 0

    for dados in PRODUTOS_INICIAIS:

        comando = (
            insert(Produto)
            .values(
                **dados,
                preco_venda=Decimal("0.00"),
                preco_vasilhame=Decimal("0.00"),
                ativo=True
            )
            .on_conflict_do_nothing(
                index_elements=["codigo"]
            )
            .returning(Produto.id)
        )

        resultado = db.execute(comando).scalar_one_or_none()

        if resultado is not None:
            inseridos += 1
        else:
            ignorados += 1

    return {
        "total": len(PRODUTOS_INICIAIS),
        "inseridos": inseridos,
        "ignorados": ignorados
    }


def main():

    print("========== SEED DE PRODUTOS ==========")

    try:

        with SessionLocal.begin() as db:
            resultado = popular_produtos(db)

        print("\n========== RESUMO ==========")
        print(f"Produtos previstos: {resultado['total']}")
        print(f"Produtos inseridos: {resultado['inseridos']}")
        print(f"Produtos ignorados: {resultado['ignorados']}")
        print("\nInicialização concluída com sucesso!")

    except Exception as erro:

        print("\nFalha na inicialização dos produtos.")
        print(f"Detalhes: {erro}")

        raise


if __name__ == "__main__":
    main()