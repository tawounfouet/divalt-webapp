# apps/core/services/email_service.py
import logging
from typing import List, Dict, Optional, Union
from django.core.mail import send_mail, EmailMultiAlternatives
from django.template.loader import render_to_string
from django.conf import settings
from django.utils.html import strip_tags
from ..models import AuditLog

logger = logging.getLogger(__name__)


class EmailService:
    """Service centralisé pour l'envoi d'emails"""

    def __init__(self):
        self.from_email = getattr(
            settings, "DEFAULT_FROM_EMAIL", "noreply@eurekanet.com"
        )

    def send_template_email(
        self,
        to_emails: Union[str, List[str]],
        subject: str,
        template_name: str,
        context: Dict = None,
        from_email: str = None,
        fail_silently: bool = False,
        user=None,
    ) -> bool:
        """
        Envoie un email basé sur un template HTML

        Args:
            to_emails: Destinataire(s)
            subject: Sujet de l'email
            template_name: Nom du template (ex: 'authentication/emails/welcome.html')
            context: Contexte pour le template
            from_email: Expéditeur personnalisé
            fail_silently: Ignorer les erreurs silencieusement
            user: Utilisateur pour l'audit
        """
        # Vérifier si les notifications par email sont désactivées
        if getattr(settings, "DISABLE_EMAIL_NOTIFICATIONS", False):
            logger.info(
                f"Email désactivé pour {to_emails} - DISABLE_EMAIL_NOTIFICATIONS=True"
            )
            return False

        try:
            if isinstance(to_emails, str):
                to_emails = [to_emails]

            context = context or {}
            context.update(
                {
                    "site_name": "Eurekanet",
                    "site_url": getattr(settings, "SITE_URL", "https://eurekanet.com"),
                    "support_email": getattr(
                        settings, "SUPPORT_EMAIL", "support@eurekanet.com"
                    ),
                }
            )

            # Générer le contenu HTML
            html_content = render_to_string(template_name, context)
            text_content = strip_tags(html_content)

            # Créer l'email
            email = EmailMultiAlternatives(
                subject=subject,
                body=text_content,
                from_email=from_email or self.from_email,
                to=to_emails,
            )
            email.attach_alternative(html_content, "text/html")

            # Envoyer l'email
            result = email.send(fail_silently=fail_silently)

            # Audit log
            if user:
                AuditLog.objects.create(
                    user=user,
                    action_type=AuditLog.ActionType.EMAIL_SENT,
                    description=f"Email envoyé: {subject} à {', '.join(to_emails)}",
                    metadata={
                        "template": template_name,
                        "recipients": to_emails,
                        "subject": subject,
                    },
                )

            logger.info(f"Email envoyé avec succès: {subject} à {', '.join(to_emails)}")
            return result > 0

        except Exception as e:
            logger.error(f"Erreur lors de l'envoi d'email: {str(e)}")

            # Audit log d'erreur
            if user:
                AuditLog.objects.create(
                    user=user,
                    action_type=AuditLog.ActionType.ERROR,
                    description=f"Erreur envoi email: {str(e)}",
                    metadata={
                        "template": template_name,
                        "recipients": to_emails,
                        "error": str(e),
                    },
                )

            if not fail_silently:
                raise
            return False

    def send_bulk_emails(self, emails_data: List[Dict], user=None) -> Dict[str, int]:
        """
        Envoie plusieurs emails en lot

        Args:
            emails_data: Liste de dictionnaires avec les données d'email
            user: Utilisateur pour l'audit
        """
        results = {"sent": 0, "failed": 0}

        for email_data in emails_data:
            success = self.send_template_email(
                to_emails=email_data["to_emails"],
                subject=email_data["subject"],
                template_name=email_data["template_name"],
                context=email_data.get("context", {}),
                from_email=email_data.get("from_email"),
                fail_silently=True,
                user=user,
            )

            if success:
                results["sent"] += 1
            else:
                results["failed"] += 1

        return results
