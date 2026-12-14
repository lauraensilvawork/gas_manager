import os

os.environ["APP_ENV"] = "test"
os.environ["DB_NAME"] = "gas_manager_test"

from app.core.config import settings

if (
    settings.DB_NAME != "gas_manager_test"
    or settings.APP_ENV != "test"
    or settings.DB_HOST not in ("localhost", "127.0.0.1")
):
    raise RuntimeError(
        "Os testes devem utilizar exclusivamente "
        "o banco local gas_manager_test."
    )