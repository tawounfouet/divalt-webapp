"""
Module Core - Modèles de base et utilitaires
Fournit les modèles de base avec audit trail pour tous les autres modules
"""

import uuid
import logging
import json
from typing import Optional
from django.db import models
from django.contrib.contenttypes.models import ContentType
from django.contrib.contenttypes.fields import GenericForeignKey
from django.utils import timezone
from django.core.mail import send_mail
from django.template.loader import render_to_string
from django.conf import settings
from django.core.exceptions import ValidationError


logger = logging.getLogger(__name__)


class ActiveManager(models.Manager):
    """Manager pour filtrer les objets actifs"""

    def get_queryset(self):
        return super().get_queryset().filter(is_active=True)


class BaseModel(models.Model):
    """
    Modèle de base avec audit trail complet

    Tous les modèles de l'application doivent hériter de ce modèle
    pour garantir la traçabilité et la cohérence
    """

    id = models.UUIDField(
        primary_key=True,
        default=uuid.uuid4,
        editable=False,
        help_text="Identifiant unique UUID",
    )

    # Audit temporel
    created_at = models.DateTimeField(
        auto_now_add=True, help_text="Date et heure de création", db_index=True
    )
    updated_at = models.DateTimeField(
        auto_now=True, help_text="Date et heure de dernière modification", db_index=True
    )

    # Audit utilisateur
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="%(class)s_created",
        null=True,
        blank=True,
        help_text="Utilisateur ayant créé cet enregistrement",
    )

    updated_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="%(class)s_updated",
        null=True,
        blank=True,
        help_text="Utilisateur ayant modifié cet enregistrement",
    )

    # Soft delete
    is_active = models.BooleanField(
        default=True, help_text="Indique si l'enregistrement est actif", db_index=True
    )

    # Managers
    objects = models.Manager()  # Manager par défaut
    active_objects = ActiveManager()  # Manager pour les objets actifs

    class Meta:
        abstract = True
        ordering = ["-created_at"]

    def soft_delete(self, user=None):
        """Suppression logique de l'enregistrement"""
        self.is_active = False
        self.updated_by = user
        self.save(update_fields=["is_active", "updated_by", "updated_at"])

        # Log l'action de suppression
        if hasattr(self, "_log_action"):
            self._log_action("delete", f"Suppression logique de {self}", user)

    def restore(self, user=None):
        """Restauration d'un enregistrement supprimé logiquement"""
        self.is_active = True
        self.updated_by = user
        self.save(update_fields=["is_active", "updated_by", "updated_at"])

        # Log l'action de restauration
        if hasattr(self, "_log_action"):
            self._log_action("restore", f"Restauration de {self}", user)

    def _log_action(self, action_type: str, description: str, user=None):
        """Méthode helper pour logger les actions"""
        try:
            from .models import AuditLog
            AuditLog.objects.create(
                user=user,
                action_type=action_type,
                content_object=self,
                description=description,
            )
        except Exception as e:
            logger.error(f"Erreur lors du logging de l'action {action_type}: {e}")

    def save(self, *args, **kwargs):
        """Override save pour logging automatique"""
        is_new = self.pk is None
        action_type = "create" if is_new else "update"

        # Récupérer l'utilisateur du contexte si disponible
        user = kwargs.pop("user", None)
        if user and hasattr(self, "updated_by"):
            if is_new and hasattr(self, "created_by"):
                self.created_by = user
            self.updated_by = user

        super().save(*args, **kwargs)

        # Log automatique des actions CRUD
        if hasattr(self, "_log_action") and not getattr(self, "_skip_audit_log", False):
            description = f"{'Création' if is_new else 'Modification'} de {self}"
            self._log_action(action_type, description, user)


class AuditLog(BaseModel):
    """
    Log d'audit des opérations critiques

    Enregistre toutes les actions importantes dans le système
    pour la conformité et la traçabilité
    """

    class ActionType(models.TextChoices):
        # Actions de base
        CREATE = "create", "Création"
        UPDATE = "update", "Modification"
        DELETE = "delete", "Suppression"
        RESTORE = "restore", "Restauration"
        LOGIN = "login", "Connexion"
        LOGOUT = "logout", "Déconnexion"
        LOGIN_FAILED = "login_failed", "Échec de connexion"
        PASSWORD_CHANGE = "password_change", "Changement Mot de Passe"
        ACCOUNT_LOCKED = "account_locked", "Compte verrouillé"
        ACCOUNT_UNLOCKED = "account_unlocked", "Compte déverrouillé"

        # Actions de données
        EXPORT = "export", "Export de Données"
        IMPORT = "import", "Import de Données"
        BULK_DELETE = "bulk_delete", "Suppression en lot"
        BULK_UPDATE = "bulk_update", "Modification en lot"

        # Actions business
        TRANSACTION = "transaction", "Transaction"
        APPROVAL = "approval", "Approbation"
        REJECTION = "rejection", "Rejet"
        SUSPENSION = "suspension", "Suspension"
        ACTIVATION = "activation", "Activation"

        # Actions sur les pièces jointes
        ATTACHMENT_ADDED = "attachment_added", "Pièce jointe ajoutée"
        ATTACHMENT_REMOVED = "attachment_removed", "Pièce jointe supprimée"

        # Actions de communication
        COMMENT_ADDED = "comment_added", "Commentaire ajouté"
        NOTIFICATION_SENT = "notification_sent", "Notification envoyée"

        # Actions de planification
        SCHEDULED = "scheduled", "Planification"
        RESCHEDULED = "rescheduled", "Reprogrammation"

    # Marquer ce modèle pour éviter l'auto-logging infini
    _skip_audit_log = True

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="audit_logs",
        null=True,
        blank=True,
        help_text="Utilisateur ayant effectué l'action (NULL pour les actions système)",
    )

    action_type = models.CharField(
        max_length=50,
        choices=ActionType.choices,
        help_text="Type d'action effectuée",
        db_index=True,
    )

    # Objet concerné (Generic Foreign Key)
    object_type = models.ForeignKey(
        ContentType, on_delete=models.CASCADE, null=True, blank=True
    )
    object_id = models.CharField(max_length=50, null=True, blank=True)
    content_object = GenericForeignKey("object_type", "object_id")

    description = models.TextField(help_text="Description détaillée de l'action")

    # Métadonnées
    ip_address = models.GenericIPAddressField(
        null=True, blank=True, help_text="Adresse IP de l'utilisateur"
    )

    user_agent = models.TextField(
        null=True, blank=True, help_text="User Agent du navigateur"
    )

    session_key = models.CharField(
        max_length=40, null=True, blank=True, help_text="Clé de session"
    )

    metadata = models.JSONField(
        default=dict, blank=True, help_text="Données supplémentaires (JSON)"
    )

    class Meta:
        db_table = "audit_log"
        verbose_name = "5.2 - Log d'Audit"
        verbose_name_plural = "5.2 - Logs d'Audit"
        indexes = [
            models.Index(fields=["user", "action_type"]),
            models.Index(fields=["object_type", "object_id"]),
            models.Index(fields=["created_at"]),
            models.Index(fields=["action_type", "created_at"]),
            models.Index(fields=["user", "created_at"]),
            models.Index(fields=["ip_address", "created_at"]),
        ]

    def __str__(self):
        user_display = self.user.email if self.user else "SYSTEME"
        return f"{user_display} - {self.get_action_type_display()} - {self.created_at}"

    @classmethod
    def log_action(
        cls,
        user,
        action_type: str,
        description: str,
        content_object=None,
        ip_address=None,
        user_agent=None,
        session_key=None,
        metadata=None,
    ):
        """Méthode utilitaire pour créer des logs d'audit"""
        try:
            return cls.objects.create(
                user=user,
                action_type=action_type,
                content_object=content_object,
                description=description,
                ip_address=ip_address,
                user_agent=user_agent,
                session_key=session_key,
                metadata=metadata or {},
            )
        except Exception as e:
            logger.error(f"Erreur lors de la création du log d'audit: {e}")
            return None


class SystemConfiguration(BaseModel):
    """
    Configuration système globale

    Stocke les paramètres de configuration de l'application
    """

    key = models.CharField(
        max_length=100, unique=True, help_text="Clé de configuration", db_index=True
    )

    value = models.TextField(help_text="Valeur de configuration")

    description = models.TextField(blank=True, help_text="Description de ce paramètre")

    is_sensitive = models.BooleanField(
        default=False, help_text="Valeur sensible (masquée dans l'admin)"
    )

    is_system = models.BooleanField(
        default=False, help_text="Paramètre système (non modifiable via l'interface)"
    )

    # Typage des valeurs pour faciliter leur utilisation
    value_type = models.CharField(
        max_length=20,
        choices=[
            ("string", "Chaîne de caractères"),
            ("integer", "Entier"),
            ("float", "Nombre décimal"),
            ("boolean", "Booléen"),
            ("json", "JSON"),
            ("url", "URL"),
            ("email", "Email"),
        ],
        default="string",
        help_text="Type de la valeur",
    )

    class Meta:
        db_table = "system_configuration"
        verbose_name = "5.1 - System Config."
        verbose_name_plural = "5.1 - System Config."
        ordering = ["key"]

    def __str__(self):
        return f"{self.key}"

    def clean(self):
        """Validation du format de la valeur selon le type"""
        if self.value_type == "integer":
            try:
                int(self.value)
            except ValueError:
                raise ValidationError({"value": "La valeur doit être un entier valide"})
        elif self.value_type == "float":
            try:
                float(self.value)
            except ValueError:
                raise ValidationError(
                    {"value": "La valeur doit être un nombre décimal valide"}
                )
        elif self.value_type == "boolean":
            if self.value.lower() not in ["true", "false", "1", "0", "yes", "no"]:
                raise ValidationError(
                    {"value": "La valeur doit être un booléen valide"}
                )
        elif self.value_type == "json":
            try:
                json.loads(self.value)
            except json.JSONDecodeError:
                raise ValidationError({"value": "La valeur doit être un JSON valide"})

    def get_typed_value(self):
        """Retourne la valeur convertie selon son type"""
        if self.value_type == "integer":
            return int(self.value)
        elif self.value_type == "float":
            return float(self.value)
        elif self.value_type == "boolean":
            return self.value.lower() in ["true", "1", "yes"]
        elif self.value_type == "json":
            return json.loads(self.value)
        return self.value

    @classmethod
    def get_value(cls, key, default=None):
        """Récupère une valeur de configuration typée"""
        try:
            config = cls.objects.get(key=key, is_active=True)
            return config.get_typed_value()
        except cls.DoesNotExist:
            return default

    @classmethod
    def set_value(cls, key, value, description="", user=None, value_type="string"):
        """Définit une valeur de configuration"""
        # Convertir la valeur en string pour stockage
        if isinstance(value, (dict, list)):
            str_value = json.dumps(value)
            value_type = "json"
        elif isinstance(value, bool):
            str_value = str(value).lower()
            value_type = "boolean"
        elif isinstance(value, int):
            str_value = str(value)
            value_type = "integer"
        elif isinstance(value, float):
            str_value = str(value)
            value_type = "float"
        else:
            str_value = str(value)

        config, created = cls.objects.get_or_create(
            key=key,
            defaults={
                "value": str_value,
                "value_type": value_type,
                "description": description,
                "created_by": user,
            },
        )
        if not created:
            config.value = str_value
            config.value_type = value_type
            config.description = description or config.description
            config.updated_by = user
            config.save()
        return config


class Notification(BaseModel):
    """
    Système de notifications

    Gère les notifications internes du système
    """

    class NotificationType(models.TextChoices):
        INFO = "info", "Information"
        WARNING = "warning", "Avertissement"
        ERROR = "error", "Erreur"
        SUCCESS = "success", "Succès"
        CRITICAL = "critical", "Critique"

    class Priority(models.TextChoices):
        LOW = "low", "Basse"
        NORMAL = "normal", "Normale"
        HIGH = "high", "Haute"
        URGENT = "urgent", "Urgente"

    # Support des notifications de groupe
    recipient = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="notifications",
        null=True,
        blank=True,
        help_text="Destinataire de la notification (null pour notification globale)",
    )

    # Support des groupes d'utilisateurs
    recipients_group = models.CharField(
        max_length=50,
        blank=True,
        help_text="Nom du groupe de destinataires (ex: 'admins', 'managers')",
    )

    title = models.CharField(
        max_length=200, help_text="Titre de la notification", db_index=True
    )

    message = models.TextField(help_text="Message de la notification")

    notification_type = models.CharField(
        max_length=10,
        choices=NotificationType.choices,
        default=NotificationType.INFO,
        db_index=True,
    )

    priority = models.CharField(
        max_length=10, choices=Priority.choices, default=Priority.NORMAL, db_index=True
    )

    # État
    is_read = models.BooleanField(
        default=False, help_text="Notification lue", db_index=True
    )

    read_at = models.DateTimeField(null=True, blank=True, help_text="Date de lecture")

    # Actions
    action_url = models.URLField(blank=True, help_text="URL d'action associée")

    action_text = models.CharField(
        max_length=100, blank=True, help_text="Texte du bouton d'action"
    )

    # Expiration
    expires_at = models.DateTimeField(
        null=True, blank=True, help_text="Date d'expiration", db_index=True
    )

    # Statut d'envoi email
    email_sent = models.BooleanField(default=False, help_text="Email envoyé")
    email_sent_at = models.DateTimeField(
        null=True, blank=True, help_text="Date d'envoi email"
    )
    email_error = models.TextField(blank=True, help_text="Erreur d'envoi email")

    class Meta:
        db_table = "notifications"
        verbose_name = "5.3 - Notification"
        verbose_name_plural = "5.3 - Notifications"
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["recipient", "is_read"]),
            models.Index(fields=["created_at", "priority"]),
            models.Index(fields=["expires_at"]),
            models.Index(fields=["notification_type", "created_at"]),
            models.Index(fields=["recipients_group", "is_read"]),
        ]

    def __str__(self):
        recipient_display = (
            self.recipient.email
            if self.recipient
            else f"Groupe: {self.recipients_group or 'Tous'}"
        )
        return f"{self.title} - {recipient_display}"

    def clean(self):
        """Validation des données"""
        if not self.recipient and not self.recipients_group:
            raise ValidationError(
                "Une notification doit avoir soit un destinataire soit un groupe de destinataires"
            )

    def mark_as_read(self):
        """Marquer comme lue"""
        if not self.is_read:
            self.is_read = True
            self.read_at = timezone.now()
            self.save(update_fields=["is_read", "read_at"])

    @property
    def is_expired(self):
        """Vérifie si la notification a expiré"""
        if self.expires_at:
            return timezone.now() > self.expires_at
        return False

    def send_email_notification(self):
        """Envoie un email de notification au destinataire"""
        if self.email_sent:
            return True  # Déjà envoyé

        try:
            if not self.recipient or not self.recipient.email:
                error_msg = f"Aucun email configuré pour l'utilisateur {getattr(self.recipient, 'email', 'N/A')}"
                logger.warning(error_msg)
                self.email_error = error_msg
                self.save(update_fields=["email_error"])
                return False

            # Préparer le contexte pour le template
            context = {
                "notification": self,
                "recipient": self.recipient,
                "site_name": getattr(settings, "SITE_NAME", "COOP-CA AMIFOND"),
                "current_year": timezone.now().year,
            }

            # Sujet de l'email selon le type de notification
            subject_prefix = self._get_email_subject_prefix()
            site_name = getattr(settings, "SITE_NAME", "AMIFOND")
            email_subject = f"[{site_name}] {subject_prefix} {self.title}"

            # Contenu HTML de l'email
            html_content = self._generate_email_html_content(context)

            # Contenu texte de l'email (fallback)
            text_content = self._generate_email_text_content(context)

            # Envoi de l'email
            success = send_mail(
                subject=email_subject,
                message=text_content,
                from_email=getattr(
                    settings, "DEFAULT_FROM_EMAIL", "noreply@amifond.com"
                ),
                recipient_list=[self.recipient.email],
                fail_silently=False,
                html_message=html_content,
            )

            if success:
                self.email_sent = True
                self.email_sent_at = timezone.now()
                self.save(update_fields=["email_sent", "email_sent_at"])
                logger.info(
                    f"Email de notification envoyé à {self.recipient.email} pour: {self.title}"
                )
                return True
            else:
                error_msg = f"Échec de l'envoi d'email à {self.recipient.email}"
                self.email_error = error_msg
                self.save(update_fields=["email_error"])
                logger.error(error_msg)
                return False

        except Exception as e:
            error_msg = f"Erreur lors de l'envoi d'email de notification: {str(e)}"
            self.email_error = error_msg
            self.save(update_fields=["email_error"])
            logger.error(error_msg)
            return False

    def _get_email_subject_prefix(self):
        """Retourne le préfixe du sujet selon le type"""
        prefixes = {
            self.NotificationType.INFO: "📢",
            self.NotificationType.SUCCESS: "✅",
            self.NotificationType.WARNING: "⚠️",
            self.NotificationType.ERROR: "❌",
            self.NotificationType.CRITICAL: "🚨",
        }
        return prefixes.get(self.notification_type, "📢")

    def _generate_email_html_content(self, context):
        """Génère le contenu HTML de l'email"""
        template_name = "notifications/email_notification.html"
        try:
            return render_to_string(template_name, context)
        except Exception as e:
            logger.warning(f"Template {template_name} non trouvé: {e}")
            return self._get_fallback_html_content(context)

    def _generate_email_text_content(self, context):
        """Génère le contenu texte de l'email"""
        template_name = "notifications/email_notification.txt"
        try:
            return render_to_string(template_name, context)
        except Exception as e:
            logger.warning(f"Template {template_name} non trouvé: {e}")
            return self._get_fallback_text_content(context)

    def _get_fallback_html_content(self, context):
        """Contenu HTML de fallback si pas de template"""
        return f"""
        <html>
        <body>
            <h2>{self.get_notification_type_display()} - {self.title}</h2>
            <p>{self.message}</p>
            <hr>
            <p><small>Message envoyé par {context['site_name']}</small></p>
        </body>
        </html>
        """

    def _get_fallback_text_content(self, context):
        """Contenu texte de fallback si pas de template"""
        return f"""
{self.get_notification_type_display()} - {self.title}

{self.message}

---
Message envoyé par {context['site_name']}
        """
