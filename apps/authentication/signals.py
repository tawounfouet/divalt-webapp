import uuid
import logging
from django.db.models.signals import post_save, post_delete, pre_save
from django.dispatch import receiver
from apps.core.services import NotificationService
from django.contrib.auth.signals import user_logged_in, user_logged_out
from django.utils import timezone
from django.contrib.sessions.models import Session
from django.contrib.contenttypes.models import ContentType

from .models import User, UserSession, PasswordResetToken
from apps.core.models import AuditLog, Notification

logger = logging.getLogger(__name__)


@receiver(post_save, sender=User)
def user_created_notification(sender, instance, created, **kwargs):
    """
    Notification et email de bienvenue pour nouveaux utilisateurs SaaS.
    Adapté pour différents types d'utilisateurs (customer, staff, etc.)
    """
    from django.conf import settings

    if created:
        notification_service = NotificationService()

        # Message de bienvenue selon le type d'utilisateur
        if instance.is_customer:
            welcome_title = "Bienvenue dans notre plateforme SaaS !"
            welcome_message = f"Bonjour {instance.get_display_name()}, votre compte client a été créé avec succès."
            email_template = "authentication/emails/welcome_customer.html"
            next_steps = [
                "Explorez les fonctionnalités disponibles dans votre plan",
                "Configurez votre profil et vos préférences",
                "Consultez notre documentation et tutoriels",
            ]
        elif instance.is_staff:
            welcome_title = "Bienvenue dans l'équipe !"
            welcome_message = f"Bonjour {instance.get_display_name()}, votre compte staff a été créé avec succès."
            email_template = "authentication/emails/welcome_staff.html"
            next_steps = [
                "Accédez au panneau d'administration",
                "Consultez la documentation interne",
                "Configurez vos permissions et accès",
            ]
        else:
            welcome_title = "Bienvenue !"
            welcome_message = f"Bonjour {instance.get_display_name()}, votre compte a été créé avec succès."
            email_template = "authentication/emails/welcome.html"
            next_steps = [
                "Complétez votre profil",
                "Découvrez nos services",
                "Contactez le support si besoin",
            ]

        # Créer notification avec ou sans email selon la configuration
        if getattr(settings, "DISABLE_EMAIL_NOTIFICATIONS", False):
            notification_service.create_and_send_notification(
                recipient=instance,
                title=welcome_title,
                message=welcome_message,
                notification_type="SUCCESS",
                priority="NORMAL",
            )
        else:
            notification_service.create_and_send_notification(
                recipient=instance,
                title=welcome_title,
                message=welcome_message,
                notification_type="SUCCESS",
                priority="NORMAL",
                email_template=email_template,
                email_context={
                    "welcome_message": f"Nous sommes ravis de vous accueillir dans notre plateforme !",
                    "user_plan": instance.get_plan_display(),
                    "next_steps": next_steps,
                },
            )


@receiver(post_save, sender=User)
def user_post_save(sender, instance, created, **kwargs):
    """
    Signal déclenché après la sauvegarde d'un utilisateur.
    Crée des logs d'audit et notifications selon le contexte SaaS.
    """
    if created:
        logger.info(
            f"Nouvel utilisateur créé: {instance.email} ({instance.get_role_display()}) - Plan: {instance.plan_code}"
        )

        # Créer un log d'audit pour la création
        AuditLog.objects.create(
            user=getattr(instance, "created_by", None),
            action_type=AuditLog.ActionType.CREATE,
            object_type=ContentType.objects.get_for_model(User),
            object_id=str(instance.id),
            description=f"Création du compte utilisateur: {instance.email} ({str(instance.get_role_display())}) - Plan: {str(instance.get_plan_display())}",
            metadata={
                "user_type": str(instance.get_role_display()),
                "plan": instance.plan_code,
                "is_customer": instance.is_customer,
                "is_staff": instance.is_staff,
            },
        )

        # Notifications spécifiques selon le type d'utilisateur
        if instance.is_customer:
            # Notification aux administrateurs pour nouveau client
            admin_users = User.objects.filter(is_staff=True, is_active=True)
            for admin in admin_users:
                Notification.objects.create(
                    recipient=admin,
                    title="Nouveau client inscrit",
                    message=f"Un nouveau client s'est inscrit: {instance.get_display_name()} ({instance.email}) - Plan: {str(instance.get_plan_display())}",
                    notification_type=Notification.NotificationType.INFO,
                    priority=Notification.Priority.NORMAL,
                )

        elif instance.is_staff:
            # Notification aux superutilisateurs pour nouveau staff
            superusers = User.objects.filter(is_superuser=True, is_active=True)
            for superuser in superusers:
                Notification.objects.create(
                    recipient=superuser,
                    title="Nouveau membre du staff",
                    message=f"Un nouveau membre du staff a été ajouté: {instance.get_display_name()} ({instance.email})",
                    notification_type=Notification.NotificationType.INFO,
                    priority=Notification.Priority.HIGH,
                )

    else:
        logger.info(f"Utilisateur mis à jour: {instance.email}")

        # Log d'audit pour la modification
        AuditLog.objects.create(
            user=getattr(instance, "updated_by", None),
            action_type=AuditLog.ActionType.UPDATE,
            object_type=ContentType.objects.get_for_model(User),
            object_id=str(instance.id),
            description=f"Modification du compte utilisateur: {instance.email}",
            metadata={
                "user_type": str(instance.get_role_display()),
                "plan": instance.plan_code,
            },
        )


@receiver(user_logged_in)
def user_logged_in_handler(sender, request, user, **kwargs):
    """
    Signal déclenché quand un utilisateur se connecte.
    Crée ou met à jour la session utilisateur et enregistre l'audit.
    """
    # Récupération des informations de la requête
    ip_address = get_client_ip(request)
    user_agent = request.META.get("HTTP_USER_AGENT", "")
    session_key = request.session.session_key

    # Création ou mise à jour de la session utilisateur
    user_session, created = UserSession.objects.get_or_create(
        session_key=session_key,
        defaults={
            "user": user,
            "ip_address": ip_address,
            "user_agent": user_agent,
            "is_active": True,
            "created_by": user,
        },
    )

    if not created:
        user_session.user = user
        user_session.ip_address = ip_address
        user_session.user_agent = user_agent
        user_session.is_active = True
        user_session.last_activity = timezone.now()
        user_session.updated_by = user
        user_session.save()

    # Créer un log d'audit pour la connexion
    AuditLog.objects.create(
        user=user,
        action_type=AuditLog.ActionType.LOGIN,
        description=f"Connexion utilisateur: {user.email} ({user.get_role_display()})",
        ip_address=ip_address,
        user_agent=user_agent,
        metadata={
            "session_key": session_key,
            "user_type": str(user.get_role_display()),
            "plan": user.plan_code,
        },
    )

    logger.info(
        f"Connexion utilisateur: {user.email} depuis {ip_address} - Plan: {user.plan_code}"
    )


@receiver(user_logged_out)
def user_logged_out_handler(sender, request, user, **kwargs):
    """
    Signal déclenché quand un utilisateur se déconnecte.
    Désactive la session utilisateur et enregistre l'audit.
    """
    if user and request.session.session_key:
        try:
            user_session = UserSession.objects.get(
                session_key=request.session.session_key
            )
            user_session.soft_delete(user=user)  # Utilise soft_delete du BaseModel

            # Créer un log d'audit pour la déconnexion
            AuditLog.objects.create(
                user=user,
                action_type=AuditLog.ActionType.LOGOUT,
                description=f"Déconnexion utilisateur: {user.email}",
                ip_address=get_client_ip(request),
                user_agent=request.META.get("HTTP_USER_AGENT", ""),
                metadata={
                    "session_key": request.session.session_key,
                    "user_type": str(user.get_role_display()),
                },
            )

            logger.info(f"Déconnexion utilisateur: {user.email}")
        except UserSession.DoesNotExist:
            pass


@receiver(pre_save, sender=User)
def user_pre_save(sender, instance, **kwargs):
    """
    Signal déclenché avant la sauvegarde d'un utilisateur.
    Valide et nettoie les données pour le contexte SaaS.
    """
    # Normalisation de l'email
    if instance.email:
        instance.email = instance.email.lower().strip()

    # Normalisation du username optionnel
    if instance.username:
        instance.username = instance.username.strip()

    # Normalisation des noms
    if instance.first_name:
        instance.first_name = instance.first_name.strip().title()

    if instance.last_name:
        instance.last_name = instance.last_name.strip().title()

    # Validation de la hiérarchie des rôles SaaS
    if instance.is_superuser:
        instance.is_staff = True
        # Les superutilisateurs peuvent ne pas être customers dans un SaaS


@receiver(post_delete, sender=User)
def user_post_delete(sender, instance, **kwargs):
    """
    Signal déclenché après la suppression d'un utilisateur.
    Nettoyage complet des données associées.
    """
    logger.warning(
        f"Utilisateur supprimé: {instance.email} ({instance.get_role_display()})"
    )

    # Nettoyage des sessions associées
    UserSession.objects.filter(user=instance).delete()

    # Nettoyage des tokens de réinitialisation
    PasswordResetToken.objects.filter(user=instance).delete()

    # Log d'audit pour la suppression
    AuditLog.objects.create(
        user=None,  # Pas d'utilisateur puisqu'il est supprimé
        action_type=AuditLog.ActionType.DELETE,
        object_type=ContentType.objects.get_for_model(User),
        object_id=str(instance.id),
        description=f"Suppression du compte utilisateur: {instance.email}",
        metadata={
            "deleted_user_email": instance.email,
            "user_type": str(instance.get_role_display()),
            "plan": instance.plan_code,
        },
    )


@receiver(post_save, sender=Session)
def session_post_save(sender, instance, created, **kwargs):
    """
    Signal déclenché après la sauvegarde d'une session Django.
    Met à jour la dernière activité de la UserSession correspondante.
    """
    if not created:  # Seulement pour les mises à jour
        try:
            user_session = UserSession.objects.get(session_key=instance.session_key)
            user_session.last_activity = timezone.now()
            user_session.save(update_fields=["last_activity"])
        except UserSession.DoesNotExist:
            pass


@receiver(post_delete, sender=Session)
def session_post_delete(sender, instance, **kwargs):
    """
    Signal déclenché après la suppression d'une session Django.
    Désactive la UserSession correspondante.
    """
    try:
        user_session = UserSession.objects.get(session_key=instance.session_key)
        user_session.soft_delete()  # Utilise la méthode héritée de BaseModel
    except UserSession.DoesNotExist:
        pass


@receiver(post_save, sender=PasswordResetToken)
def password_reset_token_created(sender, instance, created, **kwargs):
    """
    Signal déclenché quand un token de réinitialisation est créé.
    Gère la sécurité et les notifications.
    """
    if created:
        logger.info(f"Token de réinitialisation créé pour: {instance.user.email}")

        # Invalider les anciens tokens non utilisés du même utilisateur
        old_tokens_count = (
            PasswordResetToken.objects.filter(user=instance.user, used=False)
            .exclude(id=instance.id)
            .update(used=True)
        )

        if old_tokens_count > 0:
            logger.info(
                f"Invalidation de {old_tokens_count} ancien(s) token(s) pour: {instance.user.email}"
            )

        # Créer un log d'audit
        AuditLog.objects.create(
            user=instance.user,
            action_type=AuditLog.ActionType.PASSWORD_RESET_REQUEST,
            object_type=ContentType.objects.get_for_model(PasswordResetToken),
            object_id=str(instance.id),
            description=f"Demande de réinitialisation de mot de passe pour: {instance.user.email}",
            ip_address=instance.ip_address,
            metadata={
                "token_expires_at": (
                    instance.expires_at.isoformat() if instance.expires_at else None
                ),
                "user_type": str(instance.user.get_role_display()),
            },
        )

        # Notification de sécurité à l'utilisateur (dans l'app)
        Notification.objects.create(
            recipient=instance.user,
            title="Demande de réinitialisation de mot de passe",
            message="Une demande de réinitialisation de mot de passe a été effectuée pour votre compte. Si ce n'était pas vous, contactez immédiatement le support.",
            notification_type=Notification.NotificationType.WARNING,
            priority=Notification.Priority.HIGH,
        )


@receiver(post_save, sender=PasswordResetToken)
def password_reset_token_used(sender, instance, created, **kwargs):
    """
    Signal pour suivre l'utilisation des tokens de réinitialisation.
    """
    if not created and instance.used:
        logger.info(f"Token de réinitialisation utilisé pour: {instance.user.email}")

        # Log d'audit pour l'utilisation du token
        AuditLog.objects.create(
            user=instance.user,
            action_type=AuditLog.ActionType.PASSWORD_RESET_COMPLETE,
            object_type=ContentType.objects.get_for_model(PasswordResetToken),
            object_id=str(instance.id),
            description=f"Token de réinitialisation utilisé pour: {instance.user.email}",
            metadata={
                "token_created_at": instance.created_at.isoformat(),
                "user_type": str(instance.user.get_role_display()),
            },
        )


def get_client_ip(request):
    """
    Utilitaire pour récupérer l'adresse IP du client.
    Gère les proxies et load balancers (important pour les SaaS).
    """
    x_forwarded_for = request.META.get("HTTP_X_FORWARDED_FOR")
    if x_forwarded_for:
        ip = x_forwarded_for.split(",")[0].strip()
    else:
        ip = request.META.get("REMOTE_ADDR")
    return ip
