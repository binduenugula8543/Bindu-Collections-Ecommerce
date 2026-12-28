"""Create and verify timestamped ZIP backups of uploaded product images.

Run from the repository root:
    python backend/scripts/product_images_backup.py backup
    python backend/scripts/product_images_backup.py verify --file backups/product_images_<timestamp>.zip
"""
import argparse
import hashlib
import json
from datetime import datetime
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

ROOT_DIR = Path(__file__).resolve().parents[2]
IMAGE_DIR = ROOT_DIR / "backend" / "storage" / "product_images"
BACKUP_DIR = ROOT_DIR / "backups"
ALLOWED_EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp"}


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def backup_images() -> Path:
    if not IMAGE_DIR.is_dir():
        raise RuntimeError(f"Product image directory not found: {IMAGE_DIR}")

    files = sorted(
        path for path in IMAGE_DIR.iterdir()
        if path.is_file() and path.suffix.lower() in ALLOWED_EXTENSIONS
    )
    if not files:
        raise RuntimeError("No product images found; refusing to create an empty backup.")

    BACKUP_DIR.mkdir(parents=True, exist_ok=True)
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    archive_path = BACKUP_DIR / f"product_images_{timestamp}.zip"

    manifest = {}
    try:
        with ZipFile(archive_path, "w", compression=ZIP_DEFLATED) as archive:
            for path in files:
                data = path.read_bytes()
                relative_name = path.name
                archive.writestr(relative_name, data)
                manifest[relative_name] = {
                    "size_bytes": len(data),
                    "sha256": sha256_bytes(data),
                }
            archive.writestr(
                "backup_manifest.json",
                json.dumps(manifest, indent=2),
            )

        verify_images(archive_path)
    except Exception:
        archive_path.unlink(missing_ok=True)
        raise

    print(f"Product image backup created and verified: {archive_path}")
    print(f"Images backed up: {len(files)}")
    print(f"Archive size: {archive_path.stat().st_size:,} bytes")
    return archive_path


def verify_images(archive_path: Path) -> None:
    if not archive_path.is_file():
        raise RuntimeError(f"Backup archive not found: {archive_path}")

    with ZipFile(archive_path, "r") as archive:
        bad_entry = archive.testzip()
        if bad_entry:
            raise RuntimeError(f"Corrupt ZIP entry: {bad_entry}")

        try:
            manifest = json.loads(archive.read("backup_manifest.json"))
        except (KeyError, json.JSONDecodeError) as error:
            raise RuntimeError("Backup manifest is missing or invalid.") from error

        if not manifest:
            raise RuntimeError("Backup manifest contains no images.")

        for filename, expected in manifest.items():
            data = archive.read(filename)
            if len(data) != expected["size_bytes"]:
                raise RuntimeError(f"Size verification failed: {filename}")
            if sha256_bytes(data) != expected["sha256"]:
                raise RuntimeError(f"SHA-256 verification failed: {filename}")

    print(f"Image backup verified: {archive_path}")
    print(f"Verified image count: {len(manifest)}")


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Back up and verify Bindu Collections product images."
    )
    subparsers = parser.add_subparsers(dest="action", required=True)
    subparsers.add_parser("backup", help="Create and verify a timestamped image backup.")
    verify_parser = subparsers.add_parser("verify", help="Verify an existing image ZIP.")
    verify_parser.add_argument("--file", required=True, type=Path)
    args = parser.parse_args()

    if args.action == "backup":
        backup_images()
    else:
        verify_images(args.file.resolve())


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        raise SystemExit(f"Error: {exc}")
