from sqlalchemy import text

from app.core.config import settings
from app.db.session import engine


print("========== CONFIGURAÇÕES ==========")
print(f"Host: {settings.DB_HOST}")
print(f"Porta: {settings.DB_PORT}")
print(f"Banco: {settings.DB_NAME}")
print(f"Usuário: {settings.DB_USER}")

print("\n========== TESTE DE CONEXÃO ==========")

try:
    with engine.connect() as connection:
        resultado = connection.execute(
            text("SELECT current_database(), current_user")
        ).fetchone()

        print("Conexão realizada com sucesso!")
        print(f"Banco: {resultado[0]}")
        print(f"Usuário: {resultado[1]}")

except Exception as erro:
    print("Falha na conexão!")
    print(f"Tipo do erro: {type(erro).__name__}")
    print(f"Detalhes: {erro}")