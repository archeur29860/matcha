from flask import request
from flask_socketio import join_room
from flask_jwt_extended import decode_token
from threading import Lock
from services.users_service import set_user_online
from utils.exceptions import ValidationError, NotFoundError

_online_lock = Lock()
_connections = {}
_sid_to_user = {}

def register_socket_events(socketio):
    @socketio.on("connect")
    def handle_connect(auth=None):
        if not isinstance(auth, dict):
            return False

        token = auth.get("token")

        if not isinstance(token, str) or not token:
            raise ValidationError("connexion error: missing token")

        try:
            payload = decode_token(token)
            user_id = payload.get("sub")

            if user_id is None:
                NotFoundError("[SOCKET] connexion error: missing user")

            user_id = str(user_id)

            join_room(f"user:{user_id}")
            sid = request.sid
            with _online_lock:
                sids = _connections.setdefault(user_id, set())
                first_connection = len(sids) == 0
                sids.add(sid)
                _sid_to_user[sid] = user_id

            if first_connection:
                set_user_online(user_id, True)


            print(f"WebSocket connected: user {user_id}")
            return True

        except Exception as exc:
            # if the toke nis  unvalid or refused
            print(f"[SOCKET] connexion error: unvalid token  {type(exc).__name__}")
            return False

    @socketio.on("disconnect")
    def handle_disconnect(reason=None):
        sid = request.sid
        print(f"WebSocket disconnect : {request.sid}, raison={reason}")


        with _online_lock:
            user_id = _sid_to_user.pop(sid, None)
            if not user_id:
                last_connection = False
            else:
                sids = _connections.get(user_id, set())
                sids.discard(sid)
                last_connection = len(sids) == 0
                if last_connection:
                    _connections.pop(user_id, None)

        if last_connection:
            set_user_online(user_id, False)