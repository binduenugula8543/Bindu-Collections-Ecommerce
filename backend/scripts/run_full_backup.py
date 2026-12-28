"""Run the database and product-image backup utilities in sequence.

Run from the repository root:
    python backend/scripts/run_full_backup.py

Database and image backups are separate files under ./backups.
This script does not restore, delete, or modify application data.
"""
import subprocess
import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parents[2]
DATABASE_SCRIPT = ROOT_DIR / "backend" / "scripts" / "database_backup.py"
IMAGE_SCRIPT = ROOT_DIR / "backend" / "scripts" / "product_images_backup.py"


def run_step(label: str, command: list[str]) -> None:
    print(f"\n--- {label} ---", flush=True)
    subprocess.run(command, cwd=ROOT_DIR, check=True)


def main() -> None:
    run_step(
        "DATABASE BACKUP",
        [sys.executable, str(DATABASE_SCRIPT), "backup"],
    )
    run_step(
        "PRODUCT IMAGE BACKUP",
        [sys.executable, str(IMAGE_SCRIPT), "backup"],
    )
    print("\nFULL BACKUP COMPLETED: database and product images verified.")


if __name__ == "__main__":
    try:
        main()
    except subprocess.CalledProcessError as exc:
        raise SystemExit(
            f"Backup stopped because a step failed (exit code {exc.returncode}). "
            "Any earlier successful backup file was kept."
        )
    except Exception as exc:
        raise SystemExit(f"Backup failed: {exc}")
