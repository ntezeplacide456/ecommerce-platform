from celery import shared_task
from django.conf import settings
from django.core.mail import send_mail


@shared_task(bind=True, autoretry_for=(Exception,), retry_backoff=True, max_retries=3)
def send_verification_email(self, email, token):
    send_mail(
        "Verify your ecommerce-platform email",
        f"Use this verification token: {token}",
        getattr(settings, "DEFAULT_FROM_EMAIL", "no-reply@localhost"),
        [email],
        fail_silently=False,
    )


@shared_task(bind=True, autoretry_for=(Exception,), retry_backoff=True, max_retries=3)
def send_password_reset_email(self, email, token):
    send_mail(
        "Reset your ecommerce-platform password",
        f"Use this password reset token: {token}",
        getattr(settings, "DEFAULT_FROM_EMAIL", "no-reply@localhost"),
        [email],
        fail_silently=False,
    )
