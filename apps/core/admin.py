"""
Administration du module Core
"""

from django.contrib import admin
from django.utils.html import format_html
from django.utils import timezone
from django.conf import settings
from .models import AuditLog, SystemConfiguration, Notification


@admin.register(AuditLog)
class AuditLogAdmin(admin.ModelAdmin):
    """Administration des logs d'audit"""

    list_display = [
        "user_display",
        "action_type",
        "description_short",
        "object_display",
        "ip_address",
        "created_at",
    ]

    list_filter = [
        "action_type",
        "object_type",
        "created_at",
        "user",
    ]

    search_fields = ["description", "user__email", "ip_address"]

    date_hierarchy = "created_at"

    readonly_fields = [
        "id",
        "created_at",
        "updated_at",
        "created_by",
        "updated_by",
        "user",
        "action_type",
        "object_type",
        "object_id",
        "content_object",
        "description",
        "ip_address",
        "user_agent",
        "session_key",
        "metadata",
    ]

    def has_add_permission(self, request):
        """Empêcher l'ajout manuel de logs"""
        return False

    def has_change_permission(self, request, obj=None):
        """Empêcher la modification des logs"""
        return False

    def has_delete_permission(self, request, obj=None):
        """Empêcher la suppression des logs"""
        return False

    def user_display(self, obj):
        """Affichage de l'utilisateur"""
        if obj.user:
            return obj.user.email
        return "SYSTÈME"

    user_display.short_description = "Utilisateur"

    def description_short(self, obj):
        """Description tronquée"""
        if len(obj.description) > 80:
            return obj.description[:80] + "..."
        return obj.description

    description_short.short_description = "Description"

    def object_display(self, obj):
        """Affichage de l'objet concerné"""
        if obj.content_object:
            return str(obj.content_object)
        return f"{obj.object_type} #{obj.object_id}" if obj.object_type else "-"

    object_display.short_description = "Objet"


@admin.register(SystemConfiguration)
class SystemConfigurationAdmin(admin.ModelAdmin):
    """Administration de la configuration système"""

    list_display = [
        "key",
        "value_display",
        "value_type",
        "is_sensitive",
        "is_system",
        "created_by",
        "updated_at",
        "is_active",
    ]

    list_filter = [
        "value_type",
        "is_sensitive",
        "is_system",
        "is_active",
        "created_at",
        "updated_at",
    ]

    search_fields = ["key", "description"]

    readonly_fields = [
        "id",
        "created_at",
        "updated_at",
        "created_by",
        "updated_by",
    ]

    fieldsets = (
        (None, {"fields": ("key", "value", "value_type", "description")}),
        (
            "Options",
            {
                "fields": ("is_sensitive", "is_system"),
            },
        ),
        ("État", {"fields": ("is_active",)}),
        (
            "Audit",
            {
                "fields": ("created_at", "updated_at", "created_by", "updated_by"),
                "classes": ("collapse",),
            },
        ),
    )

    def value_display(self, obj):
        """Affichage masqué pour les valeurs sensibles"""
        if obj.is_sensitive:
            return "*** (masqué) ***"
        if len(obj.value) > 50:
            return obj.value[:50] + "..."
        return obj.value

    value_display.short_description = "Valeur"

    def save_model(self, request, obj, form, change):
        """Sauvegarde avec audit trail"""
        if not change:
            obj.created_by = request.user
        else:
            obj.updated_by = request.user
        super().save_model(request, obj, form, change)

    def get_readonly_fields(self, request, obj=None):
        """Empêcher la modification des paramètres système"""
        readonly = list(self.readonly_fields)
        if obj and obj.is_system:
            readonly.extend(["key", "value", "value_type", "is_sensitive", "is_system"])
        return readonly


@admin.register(Notification)
class NotificationAdmin(admin.ModelAdmin):
    """Administration des notifications"""

    list_display = [
        "title",
        "recipient_display",
        "notification_type",
        "priority",
        "is_read",
        "email_sent",
        "created_at",
        "expires_at",
        "is_active",
    ]

    list_filter = [
        "notification_type",
        "priority",
        "is_read",
        "email_sent",
        "is_active",
        "created_at",
        "expires_at",
    ]

    search_fields = [
        "title",
        "message",
        "recipient__email",
        "recipients_group",
        "action_text",
    ]

    date_hierarchy = "created_at"

    readonly_fields = [
        "id",
        "created_at",
        "updated_at",
        "created_by",
        "updated_by",
        "is_expired",
        "email_sent_at",
        "email_error",
    ]

    fieldsets = (
        (
            None,
            {
                "fields": (
                    "recipient",
                    "recipients_group",
                    "title",
                    "message",
                    "notification_type",
                    "priority",
                )
            },
        ),
        (
            "Actions",
            {
                "fields": ("action_url", "action_text"),
                "classes": ("collapse",),
            },
        ),
        (
            "Options",
            {
                "fields": ("expires_at",),
                "classes": ("collapse",),
            },
        ),
        (
            "État",
            {
                "fields": ("is_read", "read_at"),
                "classes": ("collapse",),
            },
        ),
        (
            "Email",
            {
                "fields": ("email_sent", "email_sent_at", "email_error"),
                "classes": ("collapse",),
            },
        ),
        ("Activité", {"fields": ("is_active",)}),
        (
            "Audit",
            {
                "fields": ("created_at", "updated_at", "created_by", "updated_by"),
                "classes": ("collapse",),
            },
        ),
    )

    def recipient_display(self, obj):
        """Affichage du destinataire"""
        if obj.recipient:
            return obj.recipient.email
        elif obj.recipients_group:
            return f"Groupe: {obj.recipients_group}"
        return "Tous"

    recipient_display.short_description = "Destinataire"

    def is_expired(self, obj):
        """Indique si la notification a expiré"""
        if obj.is_expired:
            return format_html('<span style="color: red;">✗ Expirée</span>')
        return format_html('<span style="color: green;">✓ Active</span>')

    is_expired.short_description = "Statut"

    def save_model(self, request, obj, form, change):
        """Sauvegarde avec audit trail"""
        if not change:
            obj.created_by = request.user
        else:
            obj.updated_by = request.user
        super().save_model(request, obj, form, change)

    actions = ["mark_as_read", "send_email_notifications", "extend_expiration"]

    def mark_as_read(self, request, queryset):
        """Marquer comme lues"""
        updated = 0
        for notification in queryset:
            if not notification.is_read:
                notification.mark_as_read()
                updated += 1
        self.message_user(
            request, f"{updated} notification(s) marquée(s) comme lue(s)."
        )

    mark_as_read.short_description = "Marquer comme lues"

    def send_email_notifications(self, request, queryset):
        """Envoyer les emails de notification"""
        sent = 0
        for notification in queryset.filter(email_sent=False, recipient__isnull=False):
            if notification.send_email_notification():
                sent += 1
        self.message_user(request, f"{sent} email(s) de notification envoyé(s).")

    send_email_notifications.short_description = "Envoyer les emails"

    def extend_expiration(self, request, queryset):
        """Étendre l'expiration de 7 jours"""
        from datetime import timedelta
        from django.utils import timezone

        updated = queryset.update(expires_at=timezone.now() + timedelta(days=7))
        self.message_user(
            request, f"Expiration étendue de 7 jours pour {updated} notification(s)."
        )

    extend_expiration.short_description = "Étendre l'expiration (+7 jours)"
