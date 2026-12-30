from celery import shared_task
from django.conf import settings
from django.core.mail import send_mail


@shared_task(bind=True, autoretry_for=(Exception,), retry_backoff=True, max_retries=3)
def send_invitation_email(self, email, business_name, token):
    send_mail(
        f"Invitation to join {business_name}",
        f"Use this invitation token to accept: {token}",
        getattr(settings, "DEFAULT_FROM_EMAIL", "no-reply@localhost"),
        [email],
        fail_silently=False,
    )
