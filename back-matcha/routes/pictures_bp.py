from pathlib import Path
import os

from flask import Blueprint, send_from_directory, abort, request
import services.pictures_service as s
from werkzeug.utils import secure_filename

from utils.exceptions import ValidationError, NotFoundError
from utils.response import success, error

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

ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg'}

def allowed_file(filename):
    return '.' in filename and \
           filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

@pictures_bp.route('/api/pictures/', methods=['POST'])
def upload_file():
    # check if the post request has the file part
    if 'file' not in request.files:
        raise ValidationError("No file part")
    
    file = request.files['file']
    
    # If the user does not select a file, the browser submits an
    # empty file without a filename.
    if file.filename == '':
        raise ValidationError("No selected file")
    
    if file and allowed_file(file.filename):
        filename = secure_filename(file.filename)
        
        # Ajout de la logique sql
        path_to_save = os.path.join(PICTURES_DIR, filename)
        
        register_result = s.register_file_location(filename)
        
        file.save(path_to_save)
        return success(filename, 201)
    
    raise ValidationError("Can't solve")