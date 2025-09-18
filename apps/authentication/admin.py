from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from django.contrib.auth.forms import UserCreationForm, UserChangeForm
from django.utils.translation import gettext_lazy as _
from django.utils.html import format_html
from django.urls import reverse
from django.utils.safestring import mark_safe
from django.contrib.admin import SimpleListFilter

from .models import User, UserSession, PasswordResetToken


class PlanFilter(SimpleListFilter):
    """Filtre personnalisé pour les plans tarifaires."""

    title = _("Plan tarifaire")
    parameter_name = "plan_code"

    def lookups(self, request, model_admin):
        return User.PLAN_CHOICES

    def queryset(self, request, queryset):
        if self.value():
            return queryset.filter(plan_code=self.value())
        return queryset


class CustomUserCreationForm(UserCreationForm):
    """Formulaire de création d'utilisateur personnalisé pour SaaS."""

    class Meta:
        model = User
        fields = (
            "email",
            "username",
            "first_name",
            "last_name",
            "is_customer",
            "plan_code",
        )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["email"].help_text = "Adresse email unique pour la connexion"
        self.fields["username"].help_text = "Nom d'utilisateur optionnel"


class CustomUserChangeForm(UserChangeForm):
    """Formulaire de modification d'utilisateur personnalisé pour SaaS."""

    class Meta:
        model = User
        fields = "__all__"


@admin.register(User)
class UserAdmin(BaseUserAdmin):
    """Administration des utilisateurs adaptée pour SaaS."""

    form = CustomUserChangeForm
    add_form = CustomUserCreationForm

    # Affichage de la liste
    list_display = [
        "email",
        "username",
        "get_display_name",
        "role_display",
        "plan_display",
        "is_active",
        "date_joined",
        "last_login",
    ]
    list_filter = [
        "is_active",
        "is_staff",
        "is_superuser",
        "is_customer",
        PlanFilter,
        "date_joined",
        "last_login",
    ]
    search_fields = ["email", "username", "first_name", "last_name", "external_id"]
    ordering = ["email"]

    # Configuration des fieldsets pour l'édition
    fieldsets = (
        (
            _("Identifiants"),
            {"fields": ("email", "username")},
        ),
        (
            _("Informations personnelles"),
            {"fields": ("first_name", "last_name", "phone")},
        ),
        (
            _("Statuts et rôles"),
            {
                "fields": (
                    "is_active",
                    "is_customer",
                    "is_staff",
                    "is_superuser",
                    "plan_code",
                ),
            },
        ),
        (
            _("Permissions"),
            {
                "fields": ("groups", "user_permissions"),
                "classes": ("collapse",),
            },
        ),
        (
            _("Dates importantes"),
            {"fields": ("last_login", "date_joined"), "classes": ("collapse",)},
        ),
        (
            _("Intégrations et métadonnées"),
            {
                "fields": ("external_id", "metadata"),
                "classes": ("collapse",),
            },
        ),
        (
            _("Audit"),
            {
                "fields": ("created_at", "updated_at", "created_by", "updated_by"),
                "classes": ("collapse",),
            },
        ),
    )

    # Configuration pour l'ajout d'utilisateur
    add_fieldsets = (
        (
            _("Informations de connexion"),
            {
                "classes": ("wide",),
                "fields": (
                    "email",
                    "username",
                    "password1",
                    "password2",
                ),
            },
        ),
        (
            _("Informations personnelles"),
            {
                "fields": ("first_name", "last_name", "phone"),
            },
        ),
        (
            _("Statut et plan"),
            {
                "fields": ("is_customer", "is_staff", "plan_code"),
            },
        ),
    )

    # Champs en lecture seule
    readonly_fields = [
        "date_joined",
        "last_login",
        "created_at",
        "updated_at",
        "created_by",
        "updated_by",
    ]

    # Actions personnalisées
    actions = [
        "activate_users",
        "deactivate_users",
        "make_customers",
        "upgrade_to_pro",
        "downgrade_to_free",
        "reset_passwords",
    ]

    def get_display_name(self, obj):
        """Affiche le nom d'affichage intelligent."""
        return obj.get_display_name()

    get_display_name.short_description = _("Nom d'affichage")

    def role_display(self, obj):
        """Affiche le rôle avec des couleurs adaptées SaaS."""
        role = obj.get_role_display()
        colors = {
            "Administrateur": "#dc3545",  # Rouge
            "Staff": "#fd7e14",  # Orange
            "Client": "#28a745",  # Vert
            "Utilisateur": "#6c757d",  # Gris
        }
        color = colors.get(role, "#6c757d")
        return format_html(
            '<span style="color: {}; font-weight: bold;">{}</span>', color, role
        )

    role_display.short_description = _("Rôle")

    def plan_display(self, obj):
        """Affiche le plan avec badge coloré."""
        plan = obj.get_plan_display()
        colors = {
            "Gratuit": "#6c757d",  # Gris
            "Basique": "#17a2b8",  # Cyan
            "Professionnel": "#28a745",  # Vert
            "Entreprise": "#ffc107",  # Jaune
        }
        color = colors.get(plan, "#6c757d")
        return format_html(
            '<span style="background-color: {}; color: white; padding: 2px 8px; border-radius: 12px; font-size: 11px;">{}</span>',
            color,
            plan,
        )

    plan_display.short_description = _("Plan")

    def activate_users(self, request, queryset):
        """Active les utilisateurs sélectionnés."""
        updated = queryset.update(is_active=True)
        self.message_user(request, f"{updated} utilisateur(s) activé(s) avec succès.")

    activate_users.short_description = _("Activer les utilisateurs sélectionnés")

    def deactivate_users(self, request, queryset):
        """Désactive les utilisateurs sélectionnés."""
        updated = queryset.update(is_active=False)
        self.message_user(
            request, f"{updated} utilisateur(s) désactivé(s) avec succès."
        )

    deactivate_users.short_description = _("Désactiver les utilisateurs sélectionnés")

    def make_customers(self, request, queryset):
        """Transforme les utilisateurs sélectionnés en clients."""
        updated = queryset.update(is_customer=True)
        self.message_user(
            request, f"{updated} utilisateur(s) promu(s) client(s) avec succès."
        )

    make_customers.short_description = _("Promouvoir en clients")

    def upgrade_to_pro(self, request, queryset):
        """Upgrade les utilisateurs vers le plan professionnel."""
        updated = queryset.update(plan_code="pro")
        self.message_user(
            request, f"{updated} utilisateur(s) upgradé(s) vers le plan Pro."
        )

    upgrade_to_pro.short_description = _("Upgrade vers plan Professionnel")

    def downgrade_to_free(self, request, queryset):
        """Downgrade les utilisateurs vers le plan gratuit."""
        updated = queryset.update(plan_code="free")
        self.message_user(
            request, f"{updated} utilisateur(s) downgradé(s) vers le plan Gratuit."
        )

    downgrade_to_free.short_description = _("Downgrade vers plan Gratuit")

    def reset_passwords(self, request, queryset):
        """Force la réinitialisation des mots de passe."""
        from .models import PasswordResetToken
        from django.utils import timezone
        from datetime import timedelta

        count = 0
        for user in queryset.filter(is_active=True):
            # Créer un token de réinitialisation
            PasswordResetToken.objects.create(
                user=user,
                expires_at=timezone.now() + timedelta(days=7),  # 7 jours pour admin
                ip_address="127.0.0.1",  # Admin local
            )
            count += 1

        self.message_user(
            request,
            f"Réinitialisation forcée pour {count} utilisateur(s). Les tokens ont été créés.",
        )

    reset_passwords.short_description = _(
        "Forcer la réinitialisation des mots de passe"
    )


@admin.register(UserSession)
class UserSessionAdmin(admin.ModelAdmin):
    """Administration des sessions utilisateur adaptée SaaS."""

    list_display = [
        "user_info",
        "session_key_short",
        "ip_address",
        "created_at",
        "last_activity",
        "is_active",
        "status_display",
        "user_plan",
    ]
    list_filter = ["is_active", "created_at", "last_activity", "user__plan_code"]
    search_fields = ["user__email", "user__username", "ip_address", "session_key"]
    readonly_fields = [
        "session_key",
        "created_at",
        "last_activity",
        "is_expired",
        "user_agent_formatted",
    ]
    ordering = ["-last_activity"]

    # Actions
    actions = ["deactivate_sessions", "cleanup_expired_sessions"]

    def user_info(self, obj):
        """Affiche les infos utilisateur avec lien."""
        if obj.user:
            url = reverse("admin:authentication_user_change", args=[obj.user.pk])
            return format_html(
                '<a href="{}">{} ({})</a>',
                url,
                obj.user.get_display_name(),
                obj.user.email,
            )
        return "-"

    user_info.short_description = _("Utilisateur")

    def user_plan(self, obj):
        """Affiche le plan de l'utilisateur."""
        if obj.user:
            return obj.user.get_plan_display()
        return "-"

    user_plan.short_description = _("Plan")

    def session_key_short(self, obj):
        """Affiche une version raccourcie de la clé de session."""
        return f"{obj.session_key[:12]}..."

    session_key_short.short_description = _("Session")

    def is_expired(self, obj):
        """Affiche si la session a expiré."""
        return obj.is_expired

    is_expired.short_description = _("Expirée")
    is_expired.boolean = True

    def status_display(self, obj):
        """Affiche le statut formaté de la session."""
        if obj.is_expired:
            return format_html(
                '<span style="color: #dc3545; font-weight: bold;">⏰ Expirée</span>'
            )
        elif obj.is_active:
            return format_html(
                '<span style="color: #28a745; font-weight: bold;">🟢 Active</span>'
            )
        else:
            return format_html(
                '<span style="color: #ffc107; font-weight: bold;">⏸️ Inactive</span>'
            )

    status_display.short_description = _("Statut")

    def user_agent_formatted(self, obj):
        """Affiche le user agent formaté."""
        if obj.user_agent:
            # Parser basique pour afficher navigateur et OS
            ua = obj.user_agent
            if "Chrome" in ua:
                browser = "🌐 Chrome"
            elif "Firefox" in ua:
                browser = "🦊 Firefox"
            elif "Safari" in ua:
                browser = "🧭 Safari"
            else:
                browser = "🌍 Autre"

            if "Windows" in ua:
                os_info = "🪟 Windows"
            elif "Mac" in ua:
                os_info = "🍎 macOS"
            elif "Linux" in ua:
                os_info = "🐧 Linux"
            else:
                os_info = "📱 Mobile/Autre"

            return format_html("{} sur {}", browser, os_info)
        return "-"

    user_agent_formatted.short_description = _("Navigateur/OS")

    def deactivate_sessions(self, request, queryset):
        """Désactive les sessions sélectionnées."""
        updated = queryset.update(is_active=False)
        self.message_user(request, f"{updated} session(s) désactivée(s) avec succès.")

    deactivate_sessions.short_description = _("Désactiver les sessions sélectionnées")

    def cleanup_expired_sessions(self, request, queryset):
        """Nettoie les sessions expirées."""
        expired = queryset.filter(is_active=False)
        count = expired.count()
        expired.delete()
        self.message_user(request, f"{count} session(s) expirée(s) supprimée(s).")

    cleanup_expired_sessions.short_description = _("Supprimer les sessions expirées")

    def has_add_permission(self, request):
        """Empêche la création manuelle de sessions."""
        return False


@admin.register(PasswordResetToken)
class PasswordResetTokenAdmin(admin.ModelAdmin):
    """Administration des tokens de réinitialisation adaptée SaaS."""

    list_display = [
        "user_info",
        "token_short",
        "created_at",
        "expires_at",
        "is_valid_display",
        "used",
        "ip_address",
        "user_plan",
    ]
    list_filter = [
        "used",
        "created_at",
        "expires_at",
        "user__plan_code",
        "user__is_customer",
    ]
    search_fields = ["user__email", "user__username", "token", "ip_address"]
    readonly_fields = [
        "token",
        "created_at",
        "expires_at",
        "is_expired",
        "is_valid",
        "time_until_expiry",
    ]
    ordering = ["-created_at"]

    # Actions
    actions = ["invalidate_tokens", "cleanup_used_tokens"]

    def user_info(self, obj):
        """Affiche les infos utilisateur avec lien."""
        if obj.user:
            url = reverse("admin:authentication_user_change", args=[obj.user.pk])
            return format_html(
                '<a href="{}">{} ({})</a>',
                url,
                obj.user.get_display_name(),
                obj.user.email,
            )
        return "-"

    user_info.short_description = _("Utilisateur")

    def user_plan(self, obj):
        """Affiche le plan de l'utilisateur."""
        if obj.user:
            return obj.user.get_plan_display()
        return "-"

    user_plan.short_description = _("Plan")

    def token_short(self, obj):
        """Affiche une version raccourcie du token."""
        return f"{str(obj.token)[:12]}..."

    token_short.short_description = _("Token")

    def is_valid_display(self, obj):
        """Affiche le statut de validité du token."""
        if obj.is_valid:
            return format_html(
                '<span style="color: #28a745; font-weight: bold;">✅ Valide</span>'
            )
        elif obj.used:
            return format_html(
                '<span style="color: #6c757d; font-weight: bold;">✔️ Utilisé</span>'
            )
        else:
            return format_html(
                '<span style="color: #dc3545; font-weight: bold;">⏰ Expiré</span>'
            )

    is_valid_display.short_description = _("Statut")

    def time_until_expiry(self, obj):
        """Affiche le temps restant avant expiration."""
        if obj.is_expired:
            return format_html('<span style="color: #dc3545;">Expiré</span>')
        elif obj.used:
            return format_html('<span style="color: #6c757d;">Utilisé</span>')
        else:
            from django.utils import timezone

            time_left = obj.expires_at - timezone.now()
            hours = int(time_left.total_seconds() // 3600)
            minutes = int((time_left.total_seconds() % 3600) // 60)

            if hours > 0:
                return format_html(
                    '<span style="color: #28a745;">{}h {}min</span>', hours, minutes
                )
            else:
                return format_html(
                    '<span style="color: #ffc107;">{}min</span>', minutes
                )

    time_until_expiry.short_description = _("Temps restant")

    def invalidate_tokens(self, request, queryset):
        """Invalide les tokens sélectionnés."""
        updated = queryset.filter(used=False).update(used=True)
        self.message_user(request, f"{updated} token(s) invalidé(s) avec succès.")

    invalidate_tokens.short_description = _("Invalider les tokens sélectionnés")

    def cleanup_used_tokens(self, request, queryset):
        """Supprime les tokens utilisés ou expirés."""
        from django.utils import timezone

        old_tokens = queryset.filter(
            models.Q(used=True) | models.Q(expires_at__lt=timezone.now())
        )
        count = old_tokens.count()
        old_tokens.delete()

        self.message_user(request, f"{count} token(s) obsolète(s) supprimé(s).")

    cleanup_used_tokens.short_description = _("Supprimer les tokens obsolètes")

    def has_add_permission(self, request):
        """Empêche la création manuelle de tokens."""
        return False

    def save_model(self, request, obj, form, change):
        """Audit lors de la sauvegarde."""
        if not change:  # Nouvel objet
            obj.created_by = request.user
        obj.updated_by = request.user
        super().save_model(request, obj, form, change)
