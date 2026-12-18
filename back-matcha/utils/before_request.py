
from flask import request, jsonify, g
from flask_jwt_extended import verify_jwt_in_request, get_jwt_identity
from flask_jwt_extended.exceptions import JWTExtendedException
from jwt.exceptions import PyJWTError

from services.blocked_service import is_blocked_by
from utils.response import error


PUBLIC_ROUTES = {
    "auth.login",
    "auth.register",
    "auth.verify_email",
    "auth.resend_verif",
    "verif_email.verif_email",
    "pictures.get_picture"
}


BLOCK_CHECK_ROUTES = {
    "interaction.create_interaction": {
        "source": "json",
        "param": "to_user_id"
    },
    "userProfile.get_user_profile_by_id": {
        "source": "args",
        "param": "user_id"
    },
}


def check_auth():

    # print("ENDPOINT REÇU :", request.endpoint, flush=True)

    if request.endpoint is None:
        return None

    if request.method == "OPTIONS":
        return '', 204

    if request.endpoint in PUBLIC_ROUTES:
        # print("ROUTE PUBLIQUE AUTORISÉE :", request.endpoint, flush=True)
        return None

    # print("AUTHENTIFICATION JWT :", request.endpoint, flush=True)

    # ----------------------------------
    # AUTHENTIFICATION JWT
    # ----------------------------------

    try:
        verify_jwt_in_request()
        my_uid = get_jwt_identity()

    except (JWTExtendedException, PyJWTError) as e:
        print("JWT ERROR:", repr(e))
        return error("INVALID_TOKEN", str(e), 401)

    if not my_uid:
        return error("INVALID_UID", "Invalid user identity", 401)

    g.current_user_id = my_uid

    # ----------------------------------
    # VÉRIFICATION DES BLOQUAGES
    # ----------------------------------

    if request.endpoint in BLOCK_CHECK_ROUTES:

        config = BLOCK_CHECK_ROUTES[request.endpoint]

        if config["source"] == "args":
            target_uid = (
                request.view_args.get(config["param"])
                if request.view_args else None
            )

        elif config["source"] == "json":
            data = request.get_json(silent=True) or {}
            target_uid = data.get(config["param"])

        else:
            target_uid = None

        if target_uid is not None:

            # print("========== BLOCK CHECK ==========", flush=True)
            # print("ENDPOINT:", request.endpoint, flush=True)
            # print("CURRENT USER:", my_uid, flush=True)
            # print("TARGET USER:", target_uid, flush=True)

            # blocked = is_blocked_by(str(my_uid), str(target_uid))

            # print("IS BLOCKED:", blocked, flush=True)
            # print("=================================", flush=True)

            if is_blocked_by(str(my_uid), str(target_uid)):
                return error("ARE_BLOCKED", "You are blocked", 403)

    return None
