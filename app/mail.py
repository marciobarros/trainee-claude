import logging
import os

logger = logging.getLogger("app.mail")

SENT_EMAILS_LOG = os.path.join(os.path.dirname(os.path.dirname(__file__)), "instance", "sent_emails.log")


def send_email(to, subject, body):
    """Simula o envio de um e-mail: registra no console e em instance/sent_emails.log.

    Substitua esta função por uma integração SMTP real quando estiver pronto para produção.
    """
    message = (
        f"\n--- E-MAIL SIMULADO ---\n"
        f"Para: {to}\n"
        f"Assunto: {subject}\n"
        f"{body}\n"
        f"------------------------\n"
    )
    logger.info(message)
    print(message)
    os.makedirs(os.path.dirname(SENT_EMAILS_LOG), exist_ok=True)
    with open(SENT_EMAILS_LOG, "a", encoding="utf-8") as f:
        f.write(message)


def send_password_reset_email(user, reset_url):
    send_email(
        to=user.email,
        subject="Recuperação de senha",
        body=(
            f"Olá, {user.name}.\n\n"
            f"Recebemos uma solicitação para redefinir sua senha.\n"
            f"Acesse o link abaixo para escolher uma nova senha (válido por 24 horas):\n"
            f"{reset_url}\n\n"
            f"Se você não solicitou isso, ignore este e-mail."
        ),
    )
