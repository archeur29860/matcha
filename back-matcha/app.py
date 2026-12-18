
import os
from flask import Flask
from flask_cors import CORS
from flask_jwt_extended import JWTManager
from flask_socketio import SocketIO
from flask_mail import Mail

from utils.error_handler import register_error_handlers
from database.connection import close_db
from routes.tags_bp import tags_bp
from routes.blocked_bp import blocked_bp
from routes.users_bp import users_bp
from routes.interaction_bp import interaction_bp
from routes.userProfile_bp import userProfile_bp
from routes.pictures_bp import pictures_bp
from routes.authenticate_bp import auth_bp
from routes.connected_bp import connected_bp
from routes.situgeo_bp import situgeo_bp
from routes.chat_bp import chat_bp
from routes.matches_bp import matches_bp 
from routes.verif_email_bp import verif_email_bp
from routes.suggestions_bp import suggestions_bp 

from utils.before_request import check_auth

JWT_SECRET_KEY = os.environ["JWT_SECRET_KEY"]

app = Flask(__name__)

# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------

FRONTEND_ORIGIN = os.getenv(
    "FRONTEND_ORIGIN",
    "http://localhost:5174",
)
ALLOWED_ORIGINS = [FRONTEND_ORIGIN, "http://127.0.0.1:5174", "http://localhost:5174"]

app.config["SECRET_KEY"] = os.environ.get(
    "SECRET_KEY",
    "dev-only-change-me",
)

CORS(
    app, 
    origins=ALLOWED_ORIGINS
)

# ---------------------------------------------------------------------------
# Socket.IO
# ---------------------------------------------------------------------------

socketio = SocketIO(
    app,
    cors_allowed_origins=ALLOWED_ORIGINS,
    async_mode="threading",
    logger=True,
    engineio_logger=False,
)

app.config["JWT_SECRET_KEY"] = JWT_SECRET_KEY

jwt = JWTManager(app)
# ---------------------------------------------------------------------------
# Mail
# ---------------------------------------------------------------------------


app.config.update(
    MAIL_SERVER=os.getenv("MAIL_SERVER", "localhost"),
    MAIL_PORT=int(os.getenv("MAIL_PORT", 1025)),
    MAIL_USE_TLS=os.getenv("MAIL_USE_TLS", "false").lower() == "true",
    MAIL_USE_SSL=False,
    MAIL_USERNAME=os.getenv("MAIL_USERNAME"),
    MAIL_PASSWORD=os.getenv("MAIL_PASSWORD"),
    MAIL_DEFAULT_SENDER=os.getenv("MAIL_DEFAULT_SENDER"),
)
app.config["FRONTEND_ORIGIN"] = FRONTEND_ORIGIN
mail = Mail(app)


from flask import jsonify

@jwt.invalid_token_loader
def invalid_token_callback(error_string):
    print("JWT INVALID:", error_string)
    return jsonify({
        "error": "INVALID_TOKEN",
        "message": error_string
    }), 422

@jwt.unauthorized_loader
def missing_token_callback(error_string):
    print("JWT MISSING:", error_string)
    return jsonify({
        "error": "MISSING_TOKEN",
        "message": error_string
    }), 401

@jwt.expired_token_loader
def expired_token_callback(jwt_header, jwt_payload):
    print("JWT EXPIRED")

app.before_request(check_auth)

# ---------------------------------------------------------------------------
# Database
# ---------------------------------------------------------------------------

app.teardown_appcontext(close_db)

# ---------------------------------------------------------------------------
# Blueprints
# ---------------------------------------------------------------------------

app.register_blueprint(tags_bp)
app.register_blueprint(blocked_bp)
app.register_blueprint(users_bp)
app.register_blueprint(interaction_bp)
app.register_blueprint(auth_bp)
app.register_blueprint(connected_bp)
app.register_blueprint(userProfile_bp)
app.register_blueprint(situgeo_bp)
app.register_blueprint(chat_bp)
app.register_blueprint(matches_bp)
app.register_blueprint(verif_email_bp)
app.register_blueprint(suggestions_bp)

app.config["JWT_SECRET_KEY"] = JWT_SECRET_KEY
app.register_blueprint(pictures_bp)

# ---------------------------------------------------------------------------
# Socket events
# ---------------------------------------------------------------------------

from sockets.events import register_socket_events

register_socket_events(socketio)

# ---------------------------------------------------------------------------
# Error handlers
# ---------------------------------------------------------------------------

register_error_handlers(app)

# ---------------------------------------------------------------------------
# Health check
# ---------------------------------------------------------------------------

@app.route("/api/health")
def health():
    return {"status": "ok"}

# ---------------------------------------------------------------------------
# Development server
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    socketio.run(
        app,
        host="0.0.0.0",
        port=5000,
        debug=True,
        allow_unsafe_werkzeug=True,
        use_reloader=False,
        log_output=True,
    )

