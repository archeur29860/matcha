from pathlib import Path
from flask import Blueprint, send_from_directory, abort
import utils.exceptions

pictures_bp = Blueprint("pictures", __name__)

PICTURES_DIR = Path(__file__).resolve().parent.parent / "pictures"

@pictures_bp.route("/api/pictures/<path:filename>", methods=["GET"])
def get_picture(filename):

    if not PICTURES_DIR.exists():
        raise NotFoundError()

    file_path = PICTURES_DIR / filename

    if not file_path.is_file():
        raise NotFoundError()

    return send_from_directory(
        str(PICTURES_DIR),
        filename,
        mimetype="image/jpeg"
    )