import os
from alembic.config import Config
from alembic import command
from psycopg import sql
from .db import engine


def main():
    if engine.dialect.name == "postgresql":
        with engine.begin() as connection:
            cursor = connection.connection.cursor()
            for role, key, bypass in [
                ("h2t_app", "APP_DB_PASSWORD", False),
                ("h2t_worker", "WORKER_DB_PASSWORD", True),
            ]:
                cursor.execute("SELECT 1 FROM pg_roles WHERE rolname=%s", (role,))
                if cursor.fetchone():
                    continue
                cursor.execute(
                    sql.SQL(
                        "CREATE ROLE {} LOGIN PASSWORD {} NOSUPERUSER NOCREATEDB NOCREATEROLE NOINHERIT {}"
                    ).format(
                        sql.Identifier(role),
                        sql.Literal(os.environ[key]),
                        sql.SQL("BYPASSRLS" if bypass else "NOBYPASSRLS"),
                    )
                )
    command.upgrade(Config("alembic.ini"), "head")


if __name__ == "__main__":
    main()
