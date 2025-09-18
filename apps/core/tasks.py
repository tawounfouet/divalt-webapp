"""
Tâches asynchrones pour l'application Core
"""

from celery import shared_task
from django.core.mail import send_mail
from django.conf import settings
import logging
import time

logger = logging.getLogger(__name__)


@shared_task(bind=True, max_retries=3)
def send_notification_email(self, recipient_email, subject, message):
    """
    Envoie un email de notification de manière asynchrone
    """
    from django.conf import settings

    # Vérifier si les notifications par email sont désactivées
    if getattr(settings, "DISABLE_EMAIL_NOTIFICATIONS", False):
        logger.info(
            f"Email notification désactivée pour {recipient_email} - DISABLE_EMAIL_NOTIFICATIONS=True"
        )
        return f"Email notification désactivée pour {recipient_email}"

    try:
        send_mail(
            subject=subject,
            message=message,
            from_email=settings.DEFAULT_FROM_EMAIL,
            recipient_list=[recipient_email],
            fail_silently=False,
        )
        logger.info(f"Email envoyé avec succès à {recipient_email}")
        return f"Email envoyé à {recipient_email}"

    except Exception as exc:
        logger.error(f"Erreur envoi email à {recipient_email}: {exc}")
        # Retry avec délai exponentiel
        raise self.retry(exc=exc, countdown=60 * (2**self.request.retries))


@shared_task
def cleanup_old_media_files():
    """
    Nettoie les anciens fichiers media (tâche programmée)
    """
    from apps.core.models import MediaFile
    from django.utils import timezone
    from datetime import timedelta

    # Supprimer les fichiers de plus de 6 mois en staging
    if settings.ENVIRONMENT == "staging":
        cutoff_date = timezone.now() - timedelta(days=180)
        old_files = MediaFile.objects.filter(
            created_at__lt=cutoff_date, is_active=False
        )

        deleted_count = 0
        for media_file in old_files:
            try:
                if media_file.file:
                    media_file.file.delete(save=False)
                media_file.delete()
                deleted_count += 1
            except Exception as e:
                logger.error(f"Erreur suppression fichier {media_file.id}: {e}")

        logger.info(f"Nettoyage terminé: {deleted_count} fichiers supprimés")
        return f"Nettoyage terminé: {deleted_count} fichiers supprimés"

    return "Nettoyage non exécuté (environnement non staging)"


@shared_task
def generate_daily_report():
    """
    Génère un rapport quotidien d'activité
    """
    from apps.core.models import MediaFile, AuditLog
    from django.utils import timezone
    from datetime import timedelta

    today = timezone.now().date()
    yesterday = today - timedelta(days=1)

    # Statistiques du jour précédent
    new_media_files = MediaFile.objects.filter(created_at__date=yesterday).count()

    audit_logs = AuditLog.objects.filter(created_at__date=yesterday).count()

    report = {
        "date": yesterday.strftime("%Y-%m-%d"),
        "new_media_files": new_media_files,
        "audit_logs": audit_logs,
        "environment": settings.ENVIRONMENT,
    }

    logger.info(f"Rapport quotidien généré: {report}")
    return report


@shared_task
def test_celery():
    """
    Tâche de test pour vérifier le bon fonctionnement de Celery
    """
    logger.info("Test Celery en cours...")
    time.sleep(2)
    logger.info("Test Celery terminé avec succès!")
    return f"Test Celery OK - Environnement: {settings.ENVIRONMENT}"
