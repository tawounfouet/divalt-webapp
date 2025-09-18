"""
Administration de l'application Media
Interface similaire à WordPress Media Library
"""

from django.contrib import admin
from django.utils.html import format_html
from django.utils import timezone
from django.conf import settings
from django.db import models
from .models import MediaFolder, MediaFile, MediaUsage


@admin.register(MediaFolder)
class MediaFolderAdmin(admin.ModelAdmin):
    """Administration des dossiers de médias"""

    list_display = [
        "name",
        "parent",
        "files_count",
        "is_public",
        "created_by",
        "created_at",
        "is_active",
    ]

    list_filter = [
        "is_public",
        "is_active",
        "created_at",
        "parent",
    ]

    search_fields = ["name", "description", "slug"]

    date_hierarchy = "created_at"

    readonly_fields = [
        "id",
        "created_at",
        "updated_at",
        "created_by",
        "updated_by",
        "files_count",
    ]

    prepopulated_fields = {"slug": ("name",)}

    fieldsets = (
        (None, {"fields": ("name", "slug", "parent", "description")}),
        ("Permissions", {"fields": ("is_public",)}),
        ("Statistiques", {"fields": ("files_count",), "classes": ("collapse",)}),
        ("État", {"fields": ("is_active",)}),
        (
            "Audit",
            {
                "fields": ("created_at", "updated_at", "created_by", "updated_by"),
                "classes": ("collapse",),
            },
        ),
    )

    def save_model(self, request, obj, form, change):
        """Sauvegarde avec audit trail"""
        if not change:
            obj.created_by = request.user
        else:
            obj.updated_by = request.user
        super().save_model(request, obj, form, change)


@admin.register(MediaFile)
class MediaFileAdmin(admin.ModelAdmin):
    """Administration des fichiers média"""

    list_display = [
        "title",
        "media_type",
        "folder",
        "file_preview",
        "file_size_display",
        "usage_count",
        "is_public",
        "created_by",
        "created_at",
        "is_active",
    ]

    list_filter = [
        "media_type",
        "folder",
        "is_public",
        "is_active",
        "created_at",
        "last_used_at",
    ]

    search_fields = ["title", "description", "tags", "alt_text", "caption"]

    date_hierarchy = "created_at"

    readonly_fields = [
        "id",
        "created_at",
        "updated_at",
        "created_by",
        "updated_by",
        "file_url",
        "thumbnail_url",
        "large_url",
        "file_extension",
        "file_size_display",
        "usage_count",
        "last_used_at",
        "dimensions_display",
    ]

    fieldsets = (
        (
            None,
            {
                "fields": (
                    "title",
                    "description",
                    "media_type",
                    "folder",
                    "file",
                    "tags",
                )
            },
        ),
        (
            "SEO & Accessibilité",
            {
                "fields": ("alt_text", "caption"),
                "classes": ("collapse",),
            },
        ),
        (
            "Informations techniques",
            {
                "fields": (
                    "file_url",
                    "file_extension",
                    "file_size_display",
                    "dimensions_display",
                    "duration",
                    "mime_type",
                ),
                "classes": ("collapse",),
            },
        ),
        (
            "Transformations (Images)",
            {
                "fields": ("thumbnail_url", "large_url"),
                "classes": ("collapse",),
            },
        ),
        (
            "Utilisation",
            {
                "fields": ("usage_count", "last_used_at"),
                "classes": ("collapse",),
            },
        ),
        ("Permissions", {"fields": ("is_public",)}),
        ("État", {"fields": ("is_active",)}),
        (
            "Audit",
            {
                "fields": ("created_at", "updated_at", "created_by", "updated_by"),
                "classes": ("collapse",),
            },
        ),
    )

    def file_preview(self, obj):
        """Aperçu du fichier"""
        if not obj.file:
            return "Aucun fichier"

        try:
            # Icônes selon le type de média
            icons = {
                obj.MediaType.IMAGE: "🖼️",
                obj.MediaType.VIDEO: "🎬",
                obj.MediaType.AUDIO: "🎵",
                obj.MediaType.DOCUMENT: "📄",
                obj.MediaType.ARCHIVE: "📦",
                obj.MediaType.OTHER: "📎",
            }
            icon = icons.get(obj.media_type, "📎")

            if obj.is_image() and obj.thumbnail_url:
                # Pour les images, afficher une miniature
                return format_html(
                    '<a href="{}" target="_blank">'
                    '<img src="{}" style="max-width: 80px; max-height: 60px; border-radius: 4px;" alt="{}"/>'
                    "</a>",
                    obj.file_url,
                    obj.thumbnail_url,
                    obj.alt_text or obj.title,
                )
            else:
                # Pour les autres fichiers, afficher l'icône et le nom
                filename = obj.title or str(obj.file).split("/")[-1]
                return format_html(
                    '<a href="{}" target="_blank">{} {}</a>',
                    obj.file_url,
                    icon,
                    filename[:30] + "..." if len(filename) > 30 else filename,
                )
        except Exception:
            return "Erreur lors du chargement"

    file_preview.short_description = "Aperçu"

    def file_size_display(self, obj):
        """Taille formatée du fichier"""
        return obj.get_file_size_formatted()

    file_size_display.short_description = "Taille"

    def file_extension(self, obj):
        """Extension du fichier"""
        ext = obj.get_file_extension()
        return ext.upper() if ext else "-"

    file_extension.short_description = "Extension"

    def dimensions_display(self, obj):
        """Dimensions pour les images/vidéos"""
        if obj.width and obj.height:
            return f"{obj.width} × {obj.height} px"
        return "-"

    dimensions_display.short_description = "Dimensions"

    def save_model(self, request, obj, form, change):
        """Sauvegarde avec audit trail"""
        if not change:
            obj.created_by = request.user
        else:
            obj.updated_by = request.user
        super().save_model(request, obj, form, change)

    actions = [
        "activate_files",
        "deactivate_files",
        "make_public",
        "make_private",
        "update_metadata",
    ]

    def activate_files(self, request, queryset):
        """Activer les fichiers sélectionnés"""
        updated = queryset.update(is_active=True)
        self.message_user(request, f"{updated} fichier(s) activé(s).")

    activate_files.short_description = "Activer les fichiers sélectionnés"

    def deactivate_files(self, request, queryset):
        """Désactiver les fichiers sélectionnés"""
        updated = queryset.update(is_active=False)
        self.message_user(request, f"{updated} fichier(s) désactivé(s).")

    deactivate_files.short_description = "Désactiver les fichiers sélectionnés"

    def make_public(self, request, queryset):
        """Rendre les fichiers publics"""
        updated = queryset.update(is_public=True)
        self.message_user(request, f"{updated} fichier(s) rendu(s) public(s).")

    make_public.short_description = "Rendre publics"

    def make_private(self, request, queryset):
        """Rendre les fichiers privés"""
        updated = queryset.update(is_public=False)
        self.message_user(request, f"{updated} fichier(s) rendu(s) privé(s).")

    make_private.short_description = "Rendre privés"

    def update_metadata(self, request, queryset):
        """Mettre à jour les métadonnées"""
        updated = 0
        for media_file in queryset:
            try:
                media_file._extract_metadata()
                media_file.save()
                updated += 1
            except Exception:
                continue

        self.message_user(
            request, f"Métadonnées mises à jour pour {updated} fichier(s)."
        )

    update_metadata.short_description = "Mettre à jour les métadonnées"


@admin.register(MediaUsage)
class MediaUsageAdmin(admin.ModelAdmin):
    """Administration des utilisations de médias"""

    list_display = [
        "media_file",
        "usage_type",
        "content_object_display",
        "field_name",
        "created_at",
    ]

    list_filter = [
        "usage_type",
        "content_type",
        "created_at",
    ]

    search_fields = [
        "media_file__title",
        "field_name",
        "object_id",
    ]

    date_hierarchy = "created_at"

    readonly_fields = [
        "id",
        "created_at",
        "updated_at",
        "created_by",
        "updated_by",
        "content_object_display",
    ]

    fieldsets = (
        (
            None,
            {
                "fields": (
                    "media_file",
                    "content_type",
                    "object_id",
                    "content_object_display",
                    "field_name",
                    "usage_type",
                )
            },
        ),
        (
            "Audit",
            {
                "fields": ("created_at", "updated_at", "created_by", "updated_by"),
                "classes": ("collapse",),
            },
        ),
    )

    def content_object_display(self, obj):
        """Affichage de l'objet utilisé"""
        if obj.content_object:
            return str(obj.content_object)
        return f"{obj.content_type} #{obj.object_id}"

    content_object_display.short_description = "Contenu utilisant le média"

    def save_model(self, request, obj, form, change):
        """Sauvegarde avec audit trail"""
        if not change:
            obj.created_by = request.user
        else:
            obj.updated_by = request.user
        super().save_model(request, obj, form, change)
