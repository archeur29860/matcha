import secrets
import hashlib
from datetime import datetime, timedelta, timezone

from services.mail_service import send_welcome_verif
from database.connection import get_db
from utils.exceptions import ConflictError, AppError

def generate_token(expire_min: int = 10):
    tok = secrets.token_urlsafe(32)
    tok_hash = hashlib.sha256(tok.encode("utf-8")).hexdigest()
    expire = datetime.now(timezone.utc) + timedelta(minutes=expire_min)
    return {
        "token": tok,
        "token_hash": tok_hash,
        "expire_at": expire,
    }

def set_verif_token(id_user, token_hash: str, expire_at)-> None:
    db = get_db()

    try:
        with db.cursor() as cursor:
            cursor.execute(
                """
                UPDATE users
                SET
                    verif_token_hash = %s,
                    verif_token_expires = %s
                WHERE id = %s
                RETURNING id
                """,
                (token_hash, expire_at, id_user),
            )

            user = cursor.fetchone()

        db.commit()

        if user is None:
            db.rollback()

            raise AppError(
                code="USER_DOESNT_EXISTS",
                message="User doesn't exist",
                status_code=404,
            )

    except Exception:
        db.rollback()
        raise

def verify_email_token(token):
    db = get_db()
    tok_hash = hashlib.sha256(token.encode("utf-8")).hexdigest()

    try:
        with db.cursor() as cursor:
            cursor.execute(
                """
                SELECT id, email, is_verified,
                       (verif_token_expires IS NULL OR verif_token_expires < NOW()) AS expired
                FROM users
                WHERE verif_token_hash = %s
                """,
                (tok_hash,),
            )
            user = cursor.fetchone()

            db.commit()

            if not user:
                raise AppError(
                    code="INVALID_VERIFICATION_TOKEN",
                    message="Invalid or expired verification token",
                    status_code=400,
                )
            

            if user["expired"]:
                return {"id": str(user["id"]), "email": user["email"], "already_verified": True}
                # raise AppError(
                #     code="VERIFICATION_TOKEN_EXPIRED",
                #     message="Verification token expired",
                #     status_code=400,
                # )

            cursor.execute(
                """
                UPDATE users
                SET is_verified = TRUE,
                    verif_token_hash = NULL,
                    verif_token_expires = NULL
                WHERE id = %s
                RETURNING id, email, is_verified
                """,
                (user["id"],),
            )
            verified_user = cursor.fetchone()

            db.commit()
            return {"id": str(verified_user["id"]),
                "email": verified_user["email"],
                "verified": verified_user["is_verified"] }

    except AppError:
        db.rollback()
        raise

    except Exception:
        db.rollback()
        raise


def resend_email(email: str, minutes) -> None:
    db = get_db()
    try:
        with db.cursor() as cursor:
            cursor.execute(
                """
                SELECT id, email, is_verified
                FROM users
                WHERE email = %s
                """,
                (email,),
            )
            user = cursor.fetchone()
    except Exception:
        db.rollback()
        raise

    if not user or user["is_verified"]:
        return

    token = generate_verification_token(minutes)
    save_verification_token(user["id"], token["token_hash"], token["expires_at"])
    send_welcome_verif(user["email"], token["token"], minutes)