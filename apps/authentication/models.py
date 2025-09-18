import uuid
import uuid
from django.contrib.auth.models import AbstractBaseUser, PermissionsMixin
from django.db import models
from django.utils import timezone
from django.utils.translation import gettext_lazy as _
from django.core.validators import RegexValidator
from django.contrib.contenttypes.models import ContentType

from .managers import UserManager
from apps.core.models import BaseModel, AuditLog


class User(AbstractBaseUser, PermissionsMixin, BaseModel):
    """
    Modèle utilisateur générique pour des applications SaaS Django.

    Utilise l'email comme identifiant principal avec username optionnel.
    Structure flexible pour s'adapter à différents types de projets SaaS.

    Champs obligatoires: email, is_active, is_staff, is_superuser
    Champs facultatifs: username, first_name, last_name, is_customer, plan_code
    """

    # Identifiants
    email = models.EmailField(
        _("Adresse email"),
        unique=True,
        db_index=True,
        help_text=_("Adresse email unique utilisée pour la connexion"),
    )

    username = models.CharField(
        _("Nom d'utilisateur"),
        max_length=150,
        blank=True,
        null=True,
        help_text=_(
            "Nom d'utilisateur optionnel (peut être utilisé comme identifiant alternatif)"
        ),
        unique=True,
    )

    # Informations personnelles
    first_name = models.CharField(
        _("Prénom"), max_length=150, blank=True, help_text=_("Prénom de l'utilisateur")
    )

    last_name = models.CharField(
        _("Nom"),
        max_length=150,
        blank=True,
        help_text=_("Nom de famille de l'utilisateur"),
    )

    # Contact
    phone_regex = RegexValidator(
        regex=r"^\+?1?\d{9,15}$",
        message=_(
            "Le numéro de téléphone doit être au format: '+999999999'. Jusqu'à 15 chiffres autorisés."
        ),
    )
    phone = models.CharField(
        _("Téléphone"),
        validators=[phone_regex],
        max_length=17,
        blank=True,
        null=True,
        help_text=_("Numéro de téléphone (format international recommandé)"),
    )

    # Statuts système Django
    is_active = models.BooleanField(
        _("Actif"),
        default=True,
        help_text=_("Indique si l'utilisateur peut se connecter"),
    )

    is_staff = models.BooleanField(
        _("Staff"),
        default=False,
        help_text=_("Indique si l'utilisateur peut accéder à l'administration"),
    )

    # Statut client SaaS (optionnel selon le projet)
    is_customer = models.BooleanField(
        _("Client"),
        default=False,
        help_text=_("Indique si l'utilisateur est un client/utilisateur final du SaaS"),
    )

    # Plan/Niveau de service (optionnel, peut être géré par un modèle séparé)
    PLAN_CHOICES = [
        ("free", _("Gratuit")),
        ("basic", _("Basique")),
        ("pro", _("Professionnel")),
        ("enterprise", _("Entreprise")),
    ]
    plan_code = models.CharField(
        _("Plan"),
        max_length=20,
        choices=PLAN_CHOICES,
        default="free",
        blank=True,
        help_text=_("Niveau de service/plan tarifaire"),
    )

    # Dates importantes
    date_joined = models.DateTimeField(
        _("Date d'inscription"),
        default=timezone.now,
        help_text=_("Date de création du compte"),
    )

    last_login = models.DateTimeField(
        _("Dernière connexion"),
        blank=True,
        null=True,
        help_text=_("Date de la dernière connexion"),
    )

    # Champs d'intégration externe
    external_id = models.CharField(
        _("ID externe"),
        max_length=100,
        blank=True,
        null=True,
        help_text=_("Identifiant dans un système externe (Stripe, OAuth, etc.)"),
    )

    # Métadonnées optionnelles (stockage JSON pour flexibilité)
    metadata = models.JSONField(
        _("Métadonnées"),
        default=dict,
        blank=True,
        help_text=_(
            "Données additionnelles spécifiques au projet (préférences, settings, etc.)"
        ),
    )

    # Configuration Django
    USERNAME_FIELD = "email"
    REQUIRED_FIELDS = []  # Seulement email requis par défaut

    # Manager personnalisé
    objects = UserManager()

    class Meta:
        verbose_name = _("Utilisateur")
        verbose_name_plural = _("Utilisateurs")
        db_table = "auth_user"
        ordering = ["email"]
        indexes = [
            models.Index(fields=["email"]),
            models.Index(fields=["username"]),
            models.Index(fields=["is_active", "is_customer"]),
            models.Index(fields=["last_name", "first_name"]),
            models.Index(fields=["external_id"]),
            models.Index(fields=["plan_code"]),
        ]
        constraints = [
            models.UniqueConstraint(
                fields=["username"],
                condition=models.Q(username__isnull=False),
                name="unique_username_when_not_null",
            )
        ]

    def __str__(self):
        """Représentation string de l'utilisateur."""
        if self.get_full_name():
            return f"{self.get_full_name()} ({self.email})"
        if self.username:
            return f"{self.username} ({self.email})"
        return self.email

    def get_full_name(self):
        """Retourne le nom complet de l'utilisateur."""
        return f"{self.first_name} {self.last_name}".strip()

    def get_short_name(self):
        """Retourne le prénom ou le username ou l'email."""
        return self.first_name or self.username or self.email.split("@")[0]

    def get_display_name(self):
        """Retourne le nom à afficher (préférence: nom complet > username > email)."""
        full_name = self.get_full_name()
        if full_name:
            return full_name
        return self.username or self.email

    def get_role_display(self):
        """Retourne le rôle principal de l'utilisateur."""
        if self.is_superuser:
            return _("Administrateur")
        elif self.is_staff:
            return _("Staff")
        elif self.is_customer:
            return _("Client")
        else:
            return _("Utilisateur")

    @property
    def role_priority(self):
        """Retourne la priorité du rôle (plus élevé = plus de permissions)."""
        if self.is_superuser:
            return 4
        elif self.is_staff:
            return 3
        elif self.is_customer:
            return 2
        else:
            return 1

    def can_manage_users(self):
        """Vérifie si l'utilisateur peut gérer d'autres utilisateurs."""
        return self.is_staff or self.is_superuser

    def can_access_admin(self):
        """Vérifie si l'utilisateur peut accéder à l'administration."""
        return self.is_staff or self.is_superuser

    def get_plan_display(self):
        """Retourne le libellé du plan."""
        return dict(self.PLAN_CHOICES).get(self.plan_code, self.plan_code)

    def set_metadata(self, key, value):
        """Définit une valeur dans les métadonnées."""
        if not self.metadata:
            self.metadata = {}
        self.metadata[key] = value

    def get_metadata(self, key, default=None):
        """Récupère une valeur des métadonnées."""
        if not self.metadata:
            return default
        return self.metadata.get(key, default)

    def create_audit_log(self, action_type, description, request=None):
        """Méthode utilitaire pour créer des logs d'audit."""
        return AuditLog.objects.create(
            user=self if action_type != AuditLog.ActionType.LOGIN else None,
            action_type=action_type,
            object_type=ContentType.objects.get_for_model(self),
            object_id=str(self.pk),
            description=description,
            ip_address=request.META.get("REMOTE_ADDR") if request else None,
            user_agent=request.META.get("HTTP_USER_AGENT") if request else None,
        )

    def clean(self):
        """Validation personnalisée du modèle."""
        super().clean()

        # Normalisation email
        if self.email:
            self.email = self.email.lower()

        # Un superuser doit être staff
        if self.is_superuser and not self.is_staff:
            self.is_staff = True

    def save(self, *args, **kwargs):
        """Sauvegarde avec validation personnalisée."""
        self.full_clean()
        super().save(*args, **kwargs)


class UserSession(BaseModel):
    """
    Modèle pour suivre les sessions utilisateur actives.
    Utilisé pour l'audit et la sécurité.
    """

    user = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name="sessions",
        verbose_name=_("Utilisateur"),
    )

    session_key = models.CharField(_("Clé de session"), max_length=40, unique=True)

    ip_address = models.GenericIPAddressField(_("Adresse IP"), blank=True, null=True)

    user_agent = models.TextField(_("User Agent"), blank=True)

    last_activity = models.DateTimeField(_("Dernière activité"), auto_now=True)

    class Meta:
        verbose_name = _("Session utilisateur")
        verbose_name_plural = _("Sessions utilisateur")
        db_table = "auth_user_session"
        ordering = ["-last_activity"]
        indexes = [
            models.Index(fields=["user", "is_active"]),
            models.Index(fields=["session_key"]),
            models.Index(fields=["last_activity"]),
        ]

    def __str__(self):
        return f"Session de {self.user.email} - {self.created_at}"

    @property
    def is_expired(self):
        """Vérifie si la session a expiré (inactive depuis plus de 24h)."""
        from datetime import timedelta

        expiry_time = self.last_activity + timedelta(hours=24)
        return timezone.now() > expiry_time


class PasswordResetToken(BaseModel):
    """
    Modèle pour gérer les tokens de réinitialisation de mot de passe.
    """

    user = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name="password_reset_tokens",
        verbose_name=_("Utilisateur"),
    )

    token = models.UUIDField(_("Token"), default=uuid.uuid4, unique=True)

    expires_at = models.DateTimeField(_("Expire le"))

    used = models.BooleanField(_("Utilisé"), default=False)

    ip_address = models.GenericIPAddressField(_("Adresse IP"), blank=True, null=True)

    class Meta:
        verbose_name = _("Token de réinitialisation")
        verbose_name_plural = _("Tokens de réinitialisation")
        db_table = "auth_password_reset_token"
        ordering = ["-created_at"]

    def __str__(self):
        return f"Token pour {self.user.email} - {self.created_at}"

    @property
    def is_expired(self):
        """Vérifie si le token a expiré."""
        return timezone.now() > self.expires_at

    @property
    def is_valid(self):
        """Vérifie si le token est valide (non utilisé et non expiré)."""
        return not self.used and not self.is_expired

    def mark_as_used(self):
        """Marque le token comme utilisé."""
        self.used = True
        self.save(update_fields=["used"])

    def save(self, *args, **kwargs):
        """Sauvegarde avec génération automatique de la date d'expiration."""
        if not self.expires_at:
            from datetime import timedelta

            self.expires_at = timezone.now() + timedelta(hours=24)
        super().save(*args, **kwargs)
