from flask import Blueprint, request
from utils.exceptions import ValidationError
from utils.validate import validate_uuid
from utils.response import success
import services.match_service as s

matches_bp = Blueprint("matches", __name__, url_prefix="/api/matches")


@matches_bp.route("/<uuid:user_id>/", methods=["GET"])
def get_matches(user_id):
    
    user_id = validate_uuid(
        user_id,
        "user_id"
    )
    
    matches_result = s.get_matches(user_id)
    
    list_profile_match = []
    if matches_result:
        for m in matches_result:
            list_profile_match.append(s.get_user_inf_from_match(m, user_id))
    
    return success(list_profile_match, 200)