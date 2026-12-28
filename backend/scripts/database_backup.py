"""
PostgreSQL backup, verification, and safe restore utility for Bindu Collections.

Usage (from the repository root):
    python backend/scripts/database_backup.py backup
    python backend/scripts/database_backup.py verify --file backups/<backup-file>.dump
    python backend/scripts/database_backup.py restore --file backups/<backup-file>.dump --target-db bindu_collections_restore --confirm-restore

Restore only into a separately created, empty database. This script never drops
or cleans database objects.
"""

import argparse
import os
import subprocess
import sys
from datetime import datetime
from pathlib import Path

from dotenv import load_dotenv


ROOT_DIR = Path(__file__).resolve().parents[2]
ENV_FILE = ROOT_DIR / "backend" / ".env"
BACKUP_DIR = ROOT_DIR / "backups"
PG_BIN = Path(r"C:\Program Files\PostgreSQL\18\bin")
PG_DUMP = PG_BIN / "pg_dump.exe"
PG_RESTORE = PG_BIN / "pg_restore.exe"


def load_database_config():
    if not ENV_FILE.is_file():
        raise RuntimeError(f"Database environment file not found: {ENV_FILE}")

    load_dotenv(ENV_FILE, override=False)

    required = ("DB_HOST", "DB_NAME", "DB_USER", "DB_PASSWORD")
    missing = [key for key in required if not os.getenv(key)]
    if missing:
        raise RuntimeError(
            "Missing required database settings in backend/.env: "
            + ", ".join(missing)
        )

    return {
        "host": os.environ["DB_HOST"],
        "port": os.getenv("DB_PORT", "5432"),
        "dbname": os.environ["DB_NAME"],
        "username": os.environ["DB_USER"],
        "password": os.environ["DB_PASSWORD"],
    }


def postgres_environment(config):
    env = os.environ.copy()
    env["PGPASSWORD"] = config["password"]
    return env


def require_tools():
    missing = [str(path) for path in (PG_DUMP, PG_RESTORE) if not path.is_file()]
    if missing:
        raise RuntimeError(
            "PostgreSQL command-line tools not found: " + ", ".join(missing)
        )


def run_command(command, env):
    subprocess.run(command, env=env, check=True)


def backup_database():
    config = load_database_config()
    require_tools()
    BACKUP_DIR.mkdir(parents=True, exist_ok=True)

    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    backup_file = BACKUP_DIR / f"{config['dbname']}_{timestamp}.dump"

    command = [
        str(PG_DUMP),
        "--host", config["host"],
        "--port", config["port"],
        "--username", config["username"],
        "--dbname", config["dbname"],
        "--format=custom",
        "--no-owner",
        "--no-acl",
        "--no-password",
        "--file", str(backup_file),
    ]

    try:
        run_command(command, postgres_environment(config))
        if not backup_file.is_file() or backup_file.stat().st_size == 0:
            raise RuntimeError("Backup file was not created or is empty.")

        verify_backup_file(backup_file)
        print(f"Backup created and verified: {backup_file}")
        print(f"Backup size: {backup_file.stat().st_size:,} bytes")
    except Exception:
        if backup_file.exists():
            backup_file.unlink()
        raise


def verify_backup_file(backup_file):
    require_tools()
    if not backup_file.is_file():
        raise RuntimeError(f"Backup file not found: {backup_file}")
    if backup_file.stat().st_size == 0:
        raise RuntimeError("Backup file is empty.")

    command = [str(PG_RESTORE), "--list", str(backup_file)]
    result = subprocess.run(
        command,
        check=True,
        capture_output=True,
        text=True,
    )
    if not result.stdout.strip():
        raise RuntimeError("Backup archive contains no readable entries.")

    print(f"Backup archive is readable: {backup_file}")
    print(f"Archive entries listed: {len(result.stdout.splitlines())}")


def restore_database(backup_file, target_db, confirmed):
    if not confirmed:
        raise RuntimeError(
            "Restore not run. Re-run with --confirm-restore after creating "
            "and checking a separate, empty target database."
        )

    config = load_database_config()
    require_tools()

    if target_db == config["dbname"]:
        raise RuntimeError(
            "Refusing to restore over the configured source database. "
            "Choose a separate, empty target database."
        )

    verify_backup_file(backup_file)

    command = [
        str(PG_RESTORE),
        "--host", config["host"],
        "--port", config["port"],
        "--username", config["username"],
        "--dbname", target_db,
        "--no-owner",
        "--no-acl",
        "--no-password",
        "--exit-on-error",
        str(backup_file),
    ]

    print(f"Restoring into separate database: {target_db}")
    print("The target database must already exist and be empty.")
    run_command(command, postgres_environment(config))
    print(f"Restore completed into database: {target_db}")


def main():
    parser = argparse.ArgumentParser(
        description="Back up, verify, or safely restore the Bindu Collections PostgreSQL database."
    )
    subparsers = parser.add_subparsers(dest="action", required=True)

    subparsers.add_parser("backup", help="Create and verify a timestamped backup.")

    verify_parser = subparsers.add_parser("verify", help="Verify a backup archive.")
    verify_parser.add_argument("--file", required=True, type=Path)

    restore_parser = subparsers.add_parser(
        "restore", help="Restore into a separate, empty database."
    )
    restore_parser.add_argument("--file", required=True, type=Path)
    restore_parser.add_argument("--target-db", required=True)
    restore_parser.add_argument("--confirm-restore", action="store_true")

    args = parser.parse_args()

    try:
        if args.action == "backup":
            backup_database()
        elif args.action == "verify":
            verify_backup_file(args.file.resolve())
        elif args.action == "restore":
            restore_database(
                args.file.resolve(),
                args.target_db,
                args.confirm_restore,
            )
    except subprocess.CalledProcessError as exc:
        print(
            f"PostgreSQL command failed with exit code {exc.returncode}. "
            "Check the database connection and permissions.",
            file=sys.stderr,
        )
        raise SystemExit(exc.returncode)
    except Exception as exc:
        print(f"Error: {exc}", file=sys.stderr)
        raise SystemExit(1)


if __name__ == "__main__":
    main()
