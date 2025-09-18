"""
Utilitaires pour l'intégration des médias dans d'autres apps
Similaire aux helpers WordPress pour l'attachement de médias
"""

from typing import Optional, List
from django.db import models
from apps.media.models import MediaFile, MediaUsage
from apps.media.services import MediaService


class MediaField:
    """
    Field helper pour lier des médias à d'autres modèles
    Utilise les bonnes pratiques de liaison sans ForeignKey direct
    """

    def __init__(self, usage_type: str = "other", multiple: bool = False):
        self.usage_type = usage_type
        self.multiple = multiple

    def contribute_to_class(self, cls, name):
        """Ajoute des méthodes à la classe pour gérer les médias"""

        # Méthode pour récupérer les médias
        def get_media_files(self) -> List[MediaFile]:
            usages = MediaUsage.objects.filter(
                content_type__model=cls._meta.model_name,
                content_type__app_label=cls._meta.app_label,
                object_id=str(self.pk),
                field_name=name,
                media_file__is_active=True,
            ).select_related("media_file")

            return [usage.media_file for usage in usages]

        # Méthode pour récupérer le premier média (pour usage single)
        def get_media_file(self) -> Optional[MediaFile]:
            media_files = self.get_media_files()
            return media_files[0] if media_files else None

        # Méthode pour attacher un média
        def attach_media(self, media_file: MediaFile, user=None):
            if not self.multiple:
                # Supprimer les médias existants si single
                self.detach_all_media()

            MediaService.register_media_usage(
                media_file=media_file,
                content_object=self,
                field_name=name,
                usage_type=self.usage_type,
                user=user,
            )

        # Méthode pour détacher un média
        def detach_media(self, media_file: MediaFile):
            MediaService.unregister_media_usage(
                media_file=media_file, content_object=self, field_name=name
            )

        # Méthode pour détacher tous les médias
        def detach_all_media(self):
            MediaUsage.objects.filter(
                content_type__model=cls._meta.model_name,
                content_type__app_label=cls._meta.app_label,
                object_id=str(self.pk),
                field_name=name,
            ).delete()

        # Ajouter les méthodes à la classe
        if self.multiple:
            setattr(cls, f"get_{name}", get_media_files)
            setattr(cls, f"attach_{name}", attach_media)
            setattr(cls, f"detach_{name}", detach_media)
            setattr(cls, f"detach_all_{name}", detach_all_media)
        else:
            setattr(cls, f"get_{name}", get_media_file)
            setattr(cls, f"attach_{name}", attach_media)
            setattr(cls, f"detach_{name}", detach_media)


# Champs prédéfinis pour les cas d'usage courants
class FeaturedImageField(MediaField):
    """Champ pour image à la une"""

    def __init__(self):
        super().__init__(usage_type="featured_image", multiple=False)


class GalleryField(MediaField):
    """Champ pour galerie d'images"""

    def __init__(self):
        super().__init__(usage_type="gallery", multiple=True)


class AttachmentField(MediaField):
    """Champ pour pièces jointes"""

    def __init__(self):
        super().__init__(usage_type="attachment", multiple=True)


class AvatarField(MediaField):
    """Champ pour avatar"""

    def __init__(self):
        super().__init__(usage_type="avatar", multiple=False)


# Mixins pour les modèles
class MediaMixin(models.Model):
    """
    Mixin pour ajouter facilement des capacités média à un modèle
    """

    class Meta:
        abstract = True

    def get_all_media(self) -> List[MediaFile]:
        """Retourne tous les médias attachés à cet objet"""
        usages = MediaUsage.objects.filter(
            content_type__model=self._meta.model_name,
            content_type__app_label=self._meta.app_label,
            object_id=str(self.pk),
            media_file__is_active=True,
        ).select_related("media_file")

        return [usage.media_file for usage in usages]

    def get_media_by_type(self, usage_type: str) -> List[MediaFile]:
        """Retourne les médias d'un type spécifique"""
        usages = MediaUsage.objects.filter(
            content_type__model=self._meta.model_name,
            content_type__app_label=self._meta.app_label,
            object_id=str(self.pk),
            usage_type=usage_type,
            media_file__is_active=True,
        ).select_related("media_file")

        return [usage.media_file for usage in usages]

    def has_media(self) -> bool:
        """Vérifie si l'objet a des médias attachés"""
        return MediaUsage.objects.filter(
            content_type__model=self._meta.model_name,
            content_type__app_label=self._meta.app_label,
            object_id=str(self.pk),
            media_file__is_active=True,
        ).exists()


# Fonctions utilitaires
def get_media_by_tags(tags: List[str]) -> List[MediaFile]:
    """Recherche de médias par tags"""
    return MediaService.search_media_files(tags=tags)


def get_recent_media(limit: int = 10) -> List[MediaFile]:
    """Retourne les médias les plus récents"""
    return list(MediaFile.active_objects.order_by("-created_at")[:limit])


def get_popular_media(limit: int = 10) -> List[MediaFile]:
    """Retourne les médias les plus utilisés"""
    return list(
        MediaFile.active_objects.filter(usage_count__gt=0).order_by("-usage_count")[
            :limit
        ]
    )


def cleanup_unused_media(days_threshold: int = 30, user=None) -> int:
    """
    Nettoie les médias non utilisés
    À utiliser dans une tâche cron ou management command
    """
    return MediaService.bulk_delete_unused_files(days_threshold, user)


# Décorateurs pour les vues
def require_media_access(view_func):
    """
    Décorateur pour vérifier l'accès aux médias
    """

    def wrapper(request, *args, **kwargs):
        # Logique de vérification d'accès aux médias
        # (peut être étendue selon les besoins)
        return view_func(request, *args, **kwargs)

    return wrapper
