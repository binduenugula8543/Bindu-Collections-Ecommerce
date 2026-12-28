
import os
from pathlib import Path
from datetime import datetime, timedelta, timezone

import jwt
from dotenv import load_dotenv
from pwdlib import PasswordHash

from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer


# Load the environment file from the backend directory.
ENV_FILE = Path(__file__).resolve().parent.parent / ".env"
load_dotenv(dotenv_path=ENV_FILE, override=True)

ADMIN_USERNAME = os.getenv("ADMIN_USERNAME")
ADMIN_PASSWORD_HASH = os.getenv("ADMIN_PASSWORD_HASH")
JWT_SECRET_KEY = os.getenv("JWT_SECRET_KEY")
JWT_ALGORITHM = os.getenv("JWT_ALGORITHM", "HS256")

try:
    ACCESS_TOKEN_EXPIRE_MINUTES = int(
        os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", "30")
    )
except ValueError:
    raise RuntimeError("Invalid token expiration configuration.")

if not all([ADMIN_USERNAME, ADMIN_PASSWORD_HASH, JWT_SECRET_KEY]):
    raise RuntimeError("Missing authentication environment variables.")

if ACCESS_TOKEN_EXPIRE_MINUTES <= 0:
    raise RuntimeError("Token expiration must be positive.")

if JWT_ALGORITHM != "HS256":
    raise RuntimeError("Unsupported JWT algorithm.")


password_hash = PasswordHash.recommended()

oauth2_scheme = OAuth2PasswordBearer(
    tokenUrl="/auth/login"
)


def hash_password(password: str) -> str:
    return password_hash.hash(password)


def verify_password(password: str, hashed_password: str) -> bool:
    try:
        return password_hash.verify(password, hashed_password)
    except Exception:
        return False


def authenticate_admin(username: str, password: str):
    if username != ADMIN_USERNAME:
        return False

    return verify_password(password, ADMIN_PASSWORD_HASH)


def create_access_token(data: dict):
    to_encode = data.copy()

    now = datetime.now(timezone.utc)
    expire = now + timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)

    to_encode.update({
        "exp": expire,
        "iat": now
    })

    return jwt.encode(
        to_encode,
        JWT_SECRET_KEY,
        algorithm=JWT_ALGORITHM
    )


def create_admin_access_token(username: str):
    return create_access_token({
        "sub": username,
        "role": "admin"
    })


def create_customer_access_token(customer_id: int, email: str):
    return create_access_token({
        "sub": str(customer_id),
        "email": email,
        "role": "customer"
    })


def decode_access_token(token: str):
    return jwt.decode(
        token,
        JWT_SECRET_KEY,
        algorithms=[JWT_ALGORITHM]
    )


def get_current_admin(
    token: str = Depends(oauth2_scheme)
):
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Invalid or expired admin authentication token.",
        headers={"WWW-Authenticate": "Bearer"}
    )

    try:
        payload = decode_access_token(token)

        username = payload.get("sub")
        role = payload.get("role")

        if username != ADMIN_USERNAME or role != "admin":
            raise credentials_exception

        return {
            "username": username,
            "role": "admin"
        }

    except jwt.InvalidTokenError:
        raise credentials_exception


def get_current_customer(
    token: str = Depends(oauth2_scheme)
):
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Invalid or expired customer authentication token.",
        headers={"WWW-Authenticate": "Bearer"}
    )

    try:
        payload = decode_access_token(token)

        customer_id = payload.get("sub")
        role = payload.get("role")

        if role != "customer" or not customer_id:
            raise credentials_exception

        customer_id = int(customer_id)

        if customer_id <= 0:
            raise credentials_exception

    except (jwt.InvalidTokenError, ValueError, TypeError):
        raise credentials_exception

    try:
        from app.database import get_customer_by_id

        customer = get_customer_by_id(customer_id)

    except Exception:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Unable to validate customer account."
        ) from None

    if customer is None:
        raise credentials_exception

    return {
        "customer_id": customer_id,
        "email": payload.get("email"),
        "role": "customer"
    }
