from urllib.parse import quote
from flask_mail import Message
from flask import current_app


def send_welcome_verif(email_address: str, token: str, expire_at):
    base = current_app.config["FRONTEND_ORIGIN"].rstrip("/")
    verify_url = f"{base}/verify?token={quote(token)}"
    msg = Message(
        subject="Welcome to Matcha Mate",
        recipients=[email_address],
        body = ("Welcome to Matcha\n\n"
            "to validate your email: \n"
            f"{verify_url}\n\n"
            "this link expired in" 
            f"{expire_at} min."
            ),
        html = ("<h2>Welcome to Matcha</h2>"
            "to validate your email: </br>"
            f'<a href="{verify_url}">it\'s me</a></p>'
            "<p>this link expired in"
            f"{expire_at} min.</p>"
            ),
    )
    current_app.extensions["mail"].send(msg)





# def send_reset_pwd(email_address):
#     msg = Message(
#         subject="Reinitiate password",
#         recipients=[email],
#     )
#     msg.html = "to reset your password :" f'<a href="{verify_url}">it\'s me</a></p>'
#     mail.send(msg)
