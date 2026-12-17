from flask import Blueprint, request

from services.token_email_service import verify_email_token
from utils.response import success, error
from utils.exceptions import AppError


verif_email_bp = Blueprint("verif_email", __name__, url_prefix="/api/verify")

@verif_email_bp.route("/", methods=["POST"])
def verif_email():
    data = request.get_json()

    if not data or "token" not in data:
        raise ValidationError("token is required")

    token = data["token"].strip()
    if not token:
        raise ValidationError("token is required")

    user = verify_email_token(token)
    if not user:
        raise AppError(
            code="INVALID_OR_EXPIRED_TOKEN",
            message="Invalid or expired verification token",
            status_code=400,
        )

    return success({"message": "Email verified"})