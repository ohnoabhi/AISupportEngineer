r"""Prepare the local project from the AISupportEngineer PowerShell terminal.

Run: & .\.venv\Scripts\python.exe .\scripts\setup.py
If .venv is missing, run with your installed Python: py -3 .\scripts\setup.py
"""

import os
from pathlib import Path
import subprocess
import sys


# This file is inside scripts/. Two parents take us to the project root.
PROJECT = Path(__file__).resolve().parent.parent
LOCAL_POSTGRES = PROJECT / ".local-postgres"
BIN = LOCAL_POSTGRES / "pgsql" / "bin"  # PostgreSQL executables, including psql and pg_ctl.
DATA = LOCAL_POSTGRES / "data"  # The PostgreSQL instance's files on disk.
PASSFILE = LOCAL_POSTGRES / "pgpass.conf"  # Saved login used by the PostgreSQL clients.
VENV_PYTHON = PROJECT / ".venv" / "Scripts" / "python.exe"
# These flags select the same host, port, and database user we used in the terminal.
DB_ARGS = ("-h", "127.0.0.1", "-p", "55432", "-U", "postgres")


def run(*args, capture=False, check=True):
    # Run a terminal command from the project folder so relative paths in import.sql work.
    # Pass the password file location to the child process and stop if a command fails.
    return subprocess.run(
        args,
        cwd=PROJECT,
        env={**os.environ, "PGPASSFILE": str(PASSFILE)},
        check=check,
        text=True,
        capture_output=capture,
    )


def main():
    pg_ctl = BIN / "pg_ctl.exe"
    psql = BIN / "psql.exe"
    # This script uses the PostgreSQL installation and cluster we initialized earlier.
    if not all(path.is_file() for path in (pg_ctl, psql, DATA / "PG_VERSION", PASSFILE)):
        raise SystemExit("Install and initialize the project-local PostgreSQL instance first.")

    # Create the project's Python environment if needed, then install its packages.
    if not VENV_PYTHON.is_file():
        run(sys.executable, "-m", "venv", ".venv")
    run(VENV_PYTHON, "-m", "pip", "install", "-r", "requirements.txt")

    # pg_ctl status returns 3 when the server is stopped. In that case, start it.
    status = run(pg_ctl, "-D", DATA, "status", check=False)
    if status.returncode == 3:
        run(pg_ctl, "-D", DATA, "-l", LOCAL_POSTGRES / "postgres.log", "-w", "start")
    else:
        status.check_returncode()

    # Connect to the default postgres database to check whether ai_support already exists.
    # psql's -c runs one SQL command. -XAt keeps the result simple enough to check in Python.
    exists = run(
        psql, *DB_ARGS, "-XAt", "-d", "postgres", "-c",
        "SELECT 1 FROM pg_database WHERE datname = 'ai_support';", capture=True,
    )
    if not exists.stdout.strip():
        run(BIN / "createdb.exe", *DB_ARGS, "ai_support")

    # On the first import, support is absent. import.sql creates it and loads the CSVs.
    # Skipping the import on later runs preserves the tickets already in the database.
    schema = run(
        psql, *DB_ARGS, "-XAt", "-d", "ai_support", "-c",
        "SELECT to_regnamespace('support') IS NOT NULL;", capture=True,
    )
    if schema.stdout.strip() == "f":
        run(psql, *DB_ARGS, "-X", "-d", "ai_support", "-f", "sql/import.sql")
    else:
        # Apply schema additions without reloading the starter CSVs.
        run(
            psql, *DB_ARGS, "-X", "-v", "ON_ERROR_STOP=1", "-d", "ai_support",
            "-f", "sql/migrations/001_investigations.sql",
            "-f", "sql/migrations/002_investigation_reviews.sql",
        )

    print("Setup complete. Start the API with:")
    print(r"& .\.venv\Scripts\python.exe -m uvicorn app.main:app")


if __name__ == "__main__":
    main()
