from pathlib import Path

import psycopg
from psycopg.rows import dict_row


def connect():
    project_dir = Path(__file__).resolve().parent.parent
    return psycopg.connect(
        host="127.0.0.1",
        port=55432,
        dbname="ai_support",
        user="postgres",
        passfile=str(project_dir / ".local-postgres" / "pgpass.conf"),
        row_factory=dict_row,
    )
