"""
Services pour la gestion des médias
Logique métier centralisée pour les opérations sur les médias
"""

import os
import logging
from typing import Optional, List, Dict, Any
from django.core.files.base import ContentFile
from django.db import transaction, models
from django.contrib.contenttypes.models import ContentType
from ..models import MediaFile, MediaFolder, MediaUsage

logger = logging.getLogger(__name__)


class MediaService:
    """Service principal pour la gestion des médias"""

    @staticmethod
    def create_media_file(
        file,
        title: str,
        description: str = "",
        folder: Optional[MediaFolder] = None,
        tags: str = "",
        alt_text: str = "",
        caption: str = "",
        user=None,
        **kwargs,
    ) -> MediaFile:
        """
        Crée un nouveau fichier média avec toutes les métadonnées
        """
        try:
            with transaction.atomic():
                media_file = MediaFile(
                    title=title,
                    description=description,
                    folder=folder,
                    tags=tags,
                    alt_text=alt_text,
                    caption=caption,
                    file=file,
                    created_by=user,
                    **kwargs,
                )

                # Le type de média sera déterminé automatiquement dans save()
                media_file.save()

                logger.info(
                    f"Fichier média créé: {media_file.title} (ID: {media_file.id})"
                )
                return media_file

        except Exception as e:
            logger.error(f"Erreur lors de la création du fichier média: {e}")
            raise

    @staticmethod
    def create_folder(
        name: str,
        slug: str = "",
        parent: Optional[MediaFolder] = None,
        description: str = "",
        is_public: bool = True,
        user=None,
    ) -> MediaFolder:
        """Crée un nouveau dossier de médias"""
        try:
            with transaction.atomic():
                if not slug:
                    from django.utils.text import slugify

                    slug = slugify(name)

                folder = MediaFolder(
                    name=name,
                    slug=slug,
                    parent=parent,
                    description=description,
                    is_public=is_public,
                    created_by=user,
                )
                folder.save()

                logger.info(f"Dossier média créé: {folder.name} (ID: {folder.id})")
                return folder

        except Exception as e:
            logger.error(f"Erreur lors de la création du dossier: {e}")
            raise

    @staticmethod
    def register_media_usage(
        media_file: MediaFile,
        content_object,
        field_name: str = "",
        usage_type: str = "other",
        user=None,
    ) -> MediaUsage:
        """Enregistre l'utilisation d'un média dans un contenu"""
        try:
            content_type = ContentType.objects.get_for_model(content_object)

            usage, created = MediaUsage.objects.get_or_create(
                media_file=media_file,
                content_type=content_type,
                object_id=str(content_object.pk),
                field_name=field_name,
                defaults={"usage_type": usage_type, "created_by": user},
            )

            if created:
                logger.info(
                    f"Utilisation de média enregistrée: {media_file.title} dans {content_object}"
                )

            return usage

        except Exception as e:
            logger.error(f"Erreur lors de l'enregistrement de l'utilisation: {e}")
            raise

    @staticmethod
    def unregister_media_usage(
        media_file: MediaFile, content_object, field_name: str = ""
    ) -> bool:
        """Supprime l'enregistrement d'utilisation d'un média"""
        try:
            content_type = ContentType.objects.get_for_model(content_object)

            deleted_count = MediaUsage.objects.filter(
                media_file=media_file,
                content_type=content_type,
                object_id=str(content_object.pk),
                field_name=field_name,
            ).delete()[0]

            if deleted_count > 0:
                logger.info(
                    f"Utilisation de média supprimée: {media_file.title} de {content_object}"
                )
                return True

            return False

        except Exception as e:
            logger.error(f"Erreur lors de la suppression de l'utilisation: {e}")
            return False

    @staticmethod
    def get_unused_media_files(days_threshold: int = 30) -> List[MediaFile]:
        """Retourne les fichiers médias non utilisés depuis X jours"""
        from django.utils import timezone
        from datetime import timedelta

        threshold_date = timezone.now() - timedelta(days=days_threshold)

        unused_files = MediaFile.objects.filter(
            is_active=True, usage_count=0, created_at__lt=threshold_date
        ).exclude(usages__isnull=False)

        return list(unused_files)

    @staticmethod
    def bulk_delete_unused_files(days_threshold: int = 30, user=None) -> int:
        """Supprime en lot les fichiers non utilisés"""
        unused_files = MediaService.get_unused_media_files(days_threshold)

        deleted_count = 0
        for media_file in unused_files:
            try:
                media_file.soft_delete(user=user)
                deleted_count += 1
            except Exception as e:
                logger.error(
                    f"Erreur lors de la suppression de {media_file.title}: {e}"
                )
                continue

        logger.info(f"{deleted_count} fichiers non utilisés supprimés")
        return deleted_count

    @staticmethod
    def search_media_files(
        query: str = "",
        media_type: str = "",
        folder: Optional[MediaFolder] = None,
        tags: List[str] = None,
        is_public: Optional[bool] = None,
    ) -> List[MediaFile]:
        """Recherche de fichiers médias avec filtres avancés"""
        queryset = MediaFile.active_objects.all()

        if query:
            queryset = (
                queryset.filter(title__icontains=query)
                | queryset.filter(description__icontains=query)
                | queryset.filter(tags__icontains=query)
            )

        if media_type:
            queryset = queryset.filter(media_type=media_type)

        if folder:
            queryset = queryset.filter(folder=folder)

        if tags:
            for tag in tags:
                queryset = queryset.filter(tags__icontains=tag)

        if is_public is not None:
            queryset = queryset.filter(is_public=is_public)

        return list(queryset.order_by("-created_at"))

    @staticmethod
    def get_media_stats() -> Dict[str, Any]:
        """Retourne les statistiques des médias"""
        total_files = MediaFile.active_objects.count()
        total_folders = MediaFolder.active_objects.count()

        # Statistiques par type
        stats_by_type = {}
        for media_type in MediaFile.MediaType.choices:
            type_code, type_label = media_type
            count = MediaFile.active_objects.filter(media_type=type_code).count()
            stats_by_type[type_label] = count

        # Taille totale (si disponible)
        total_size = (
            MediaFile.active_objects.aggregate(total_size=models.Sum("file_size"))[
                "total_size"
            ]
            or 0
        )

        # Fichiers les plus utilisés
        most_used = list(
            MediaFile.active_objects.filter(usage_count__gt=0).order_by("-usage_count")[
                :10
            ]
        )

        # Fichiers récents
        recent_files = list(MediaFile.active_objects.order_by("-created_at")[:10])

        return {
            "total_files": total_files,
            "total_folders": total_folders,
            "stats_by_type": stats_by_type,
            "total_size_bytes": total_size,
            "total_size_formatted": MediaService._format_file_size(total_size),
            "most_used_files": most_used,
            "recent_files": recent_files,
        }

    @staticmethod
    def _format_file_size(size_bytes: int) -> str:
        """Formate la taille en bytes vers une représentation lisible"""
        if size_bytes < 1024:
            return f"{size_bytes} B"
        elif size_bytes < 1024 * 1024:
            return f"{size_bytes // 1024} KB"
        elif size_bytes < 1024 * 1024 * 1024:
            return f"{size_bytes // (1024 * 1024)} MB"
        else:
            return f"{size_bytes // (1024 * 1024 * 1024)} GB"


class MediaFolderService:
    """Service spécialisé pour la gestion des dossiers"""

    @staticmethod
    def move_files_to_folder(
        files: List[MediaFile], target_folder: Optional[MediaFolder], user=None
    ) -> int:
        """Déplace des fichiers vers un dossier"""
        moved_count = 0

        for media_file in files:
            try:
                old_folder = media_file.folder
                media_file.folder = target_folder
                media_file.updated_by = user
                media_file.save(update_fields=["folder", "updated_by"])

                # Mettre à jour les compteurs
                if old_folder:
                    old_folder.update_files_count()
                if target_folder:
                    target_folder.update_files_count()

                moved_count += 1

            except Exception as e:
                logger.error(f"Erreur lors du déplacement de {media_file.title}: {e}")
                continue

        logger.info(f"{moved_count} fichiers déplacés vers {target_folder or 'racine'}")
        return moved_count

    @staticmethod
    def delete_folder_and_contents(
        folder: MediaFolder, move_files_to_parent: bool = True, user=None
    ) -> Dict[str, int]:
        """
        Supprime un dossier et gère son contenu
        """
        try:
            with transaction.atomic():
                files_moved = 0
                files_deleted = 0
                subfolders_deleted = 0

                # Gérer les fichiers
                for media_file in folder.media_files.filter(is_active=True):
                    if move_files_to_parent:
                        media_file.folder = folder.parent
                        media_file.updated_by = user
                        media_file.save(update_fields=["folder", "updated_by"])
                        files_moved += 1
                    else:
                        media_file.soft_delete(user=user)
                        files_deleted += 1

                # Gérer les sous-dossiers récursivement
                for subfolder in folder.subfolders.filter(is_active=True):
                    result = MediaFolderService.delete_folder_and_contents(
                        subfolder, move_files_to_parent, user
                    )
                    files_moved += result["files_moved"]
                    files_deleted += result["files_deleted"]
                    subfolders_deleted += result["subfolders_deleted"]

                # Supprimer le dossier
                folder.soft_delete(user=user)
                subfolders_deleted += 1

                # Mettre à jour le compteur du parent
                if folder.parent:
                    folder.parent.update_files_count()

                result = {
                    "files_moved": files_moved,
                    "files_deleted": files_deleted,
                    "subfolders_deleted": subfolders_deleted,
                }

                logger.info(f"Dossier {folder.name} supprimé avec {result}")
                return result

        except Exception as e:
            logger.error(f"Erreur lors de la suppression du dossier {folder.name}: {e}")
            raise
