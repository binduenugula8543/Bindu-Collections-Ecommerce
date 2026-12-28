
from pathlib import Path
from uuid import uuid4
import warnings

from fastapi import UploadFile
from PIL import Image, UnidentifiedImageError


# Maximum uploaded file size: 5 MB
MAX_IMAGE_SIZE = 5 * 1024 * 1024

# Maximum image dimensions
MAX_IMAGE_PIXELS = 20_000_000
MAX_IMAGE_DIMENSION = 8000

# Image storage directory
IMAGE_STORAGE_DIR = (
    Path(__file__).resolve().parent.parent
    / "storage"
    / "product_images"
)

# Supported formats and their file extensions
IMAGE_SIGNATURES = {
    "jpeg": (b"\xff\xd8\xff", ".jpg"),
    "png": (b"\x89PNG\r\n\x1a\n", ".png"),
}


def detect_image_format(header: bytes) -> tuple[str, str] | None:
    """Identify supported image formats using file signatures."""

    for image_format, (signature, extension) in IMAGE_SIGNATURES.items():
        if header.startswith(signature):
            return image_format, extension

    if header.startswith(b"RIFF") and header[8:12] == b"WEBP":
        return "webp", ".webp"

    return None


def validate_image_file(
    file_path: Path,
    detected_format: str,
) -> tuple[str, str]:
    """Verify actual image contents using Pillow."""

    format_extensions = {
        "JPEG": ("jpeg", ".jpg"),
        "PNG": ("png", ".png"),
        "WEBP": ("webp", ".webp"),
    }

    try:
        with warnings.catch_warnings():
            warnings.simplefilter("error", Image.DecompressionBombWarning)

            with Image.open(file_path) as image:
                actual_format = image.format
                width, height = image.size

                if actual_format not in format_extensions:
                    raise ValueError(
                        "Only JPEG, PNG and WebP images are supported."
                    )

                if width <= 0 or height <= 0:
                    raise ValueError("Image dimensions are invalid.")

                if (
                    width > MAX_IMAGE_DIMENSION
                    or height > MAX_IMAGE_DIMENSION
                    or width * height > MAX_IMAGE_PIXELS
                ):
                    raise ValueError(
                        "Image dimensions are too large."
                    )

                if getattr(image, "n_frames", 1) != 1:
                    raise ValueError(
                        "Animated images are not supported."
                    )

                image.verify()

            # Reopen and fully decode the image.
            with Image.open(file_path) as image:
                image.load()

        verified_format, extension = format_extensions[actual_format]

        if verified_format != detected_format:
            raise ValueError(
                "Image file content does not match its file signature."
            )

        return verified_format, extension

    except ValueError:
        raise

    except (
        UnidentifiedImageError,
        OSError,
        Image.DecompressionBombError,
        Image.DecompressionBombWarning,
    ) as error:
        raise ValueError(
            "Invalid or corrupted image. Upload a valid JPEG, PNG or WebP file."
        ) from error


async def save_product_image(upload_file: UploadFile) -> str:
    """Validate and safely save an uploaded product image."""

    IMAGE_STORAGE_DIR.mkdir(parents=True, exist_ok=True)

    temporary_path = IMAGE_STORAGE_DIR / f"{uuid4().hex}.tmp"
    total_size = 0
    header = b""

    try:
        with temporary_path.open("wb") as image_file:
            while True:
                chunk = await upload_file.read(64 * 1024)

                if not chunk:
                    break

                total_size += len(chunk)

                if total_size > MAX_IMAGE_SIZE:
                    raise ValueError("Image must not exceed 5 MB.")

                if len(header) < 12:
                    header += chunk[:12 - len(header)]

                image_file.write(chunk)

        if total_size == 0:
            raise ValueError("Uploaded image is empty.")

        detected_format = detect_image_format(header)

        if detected_format is None:
            raise ValueError(
                "Unsupported image. Upload a valid JPEG, PNG or WebP file."
            )

        image_format, _ = detected_format

        _, extension = validate_image_file(
            temporary_path,
            image_format,
        )

        # Generate a unique filename; never trust the uploaded filename.
        filename = f"{uuid4().hex}{extension}"
        final_path = IMAGE_STORAGE_DIR / filename

        temporary_path.replace(final_path)

        return f"/uploads/{filename}"

    except Exception:
        temporary_path.unlink(missing_ok=True)
        raise

    finally:
        await upload_file.close()
def delete_product_image(image_url: str | None) -> None:
    """Delete an image only if it belongs to product image storage."""

    if not image_url:
        return

    filename = Path(image_url).name

    if filename != image_url.removeprefix("/uploads/"):
        return

    allowed_extensions = {".jpg", ".png", ".webp"}

    if Path(filename).suffix.lower() not in allowed_extensions:
        return

    image_path = IMAGE_STORAGE_DIR / filename

    if image_path.is_file():
        image_path.unlink()