# apps/core/services/notification_service.py
from .email_service import EmailService
from ..models import Notification


class NotificationService:
    """Service pour gérer les notifications avec emails"""

    def __init__(self):
        self.email_service = EmailService()

    def create_and_send_notification(
        self,
        recipient,
        title: str,
        message: str,
        notification_type: str,
        priority: str = "NORMAL",
        email_template: str = None,
        email_context: dict = None,
        user=None,
    ):
        """Crée une notification et envoie l'email associé"""

        # Créer la notification
        notification = Notification.objects.create(
            recipient=recipient,
            title=title,
            message=message,
            notification_type=notification_type,
            priority=priority,
        )

        # Envoyer l'email si template fourni ET si les emails ne sont pas désactivés
        if email_template:
            from django.conf import settings

            # Vérifier si les notifications par email sont désactivées
            if getattr(settings, "DISABLE_EMAIL_NOTIFICATIONS", False):
                # Ne pas envoyer d'email si désactivé
                import logging

                logger = logging.getLogger(__name__)
                logger.info(
                    f"Email notification désactivée pour {recipient.email} - DISABLE_EMAIL_NOTIFICATIONS=True"
                )
            else:
                context = email_context or {}
                context.update({"user": recipient, "notification": notification})

                self.email_service.send_template_email(
                    to_emails=[recipient.email],
                    subject=title,
                    template_name=email_template,
                    context=context,
                    user=user,
                )

        return notification
