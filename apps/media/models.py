"""
Application Media - Gestion des fichiers et médias
Similaire à la bibliothèque de médias WordPress
"""

import uuid
import logging
import os
from typing import Optional
from django.db import models
from django.core.validators import FileExtensionValidator
from django.core.exceptions import ValidationError
from django.utils import timezone
from django.conf import settings
from django.contrib.contenttypes.models import ContentType
from django.contrib.contenttypes.fields import GenericForeignKey
from apps.core.models import BaseModel

# Imports conditionnels basés sur l'environnement
try:
    from cloudinary.models import CloudinaryField

    CLOUDINARY_AVAILABLE = True
except ImportError:
    CLOUDINARY_AVAILABLE = False

logger = logging.getLogger(__name__)

# Constantes pour les types de fichiers
ALLOWED_IMAGE_EXTENSIONS = ["jpg", "jpeg", "png", "gif", "webp", "svg", "bmp"]
ALLOWED_VIDEO_EXTENSIONS = ["mp4", "avi", "mov", "wmv", "flv", "webm", "mkv"]
ALLOWED_AUDIO_EXTENSIONS = ["mp3", "wav", "flac", "aac", "ogg", "wma"]
ALLOWED_DOCUMENT_EXTENSIONS = [
    "pdf",
    "doc",
    "docx",
    "xls",
    "xlsx",
    "ppt",
    "pptx",
    "txt",
    "rtf",
]
ALLOWED_ARCHIVE_EXTENSIONS = ["zip", "rar", "7z", "tar", "gz"]

MAX_FILE_SIZE = 50 * 1024 * 1024  # 50MB


def validate_file_size(file):
    """Valide la taille du fichier"""
    if file.size > MAX_FILE_SIZE:
        raise ValidationError(
            f"La taille du fichier ne doit pas dépasser {MAX_FILE_SIZE / (1024*1024):.0f}MB"
        )


def generate_unique_filename(filename):
    """Génère un nom de fichier unique pour éviter les conflits"""
    ext = filename.split(".")[-1].lower()
    unique_filename = f"{uuid.uuid4().hex}.{ext}"
    return unique_filename


def get_media_upload_path(instance, filename):
    """Chemin d'upload dynamique selon le type de média avec nom unique"""
    unique_filename = generate_unique_filename(filename)
    year_month = f"{timezone.now().year}/{timezone.now().month:02d}"

    if hasattr(instance, "media_type"):
        if instance.media_type == "image":
            return f"images/{year_month}/{unique_filename}"
        elif instance.media_type == "video":
            return f"videos/{year_month}/{unique_filename}"
        elif instance.media_type == "audio":
            return f"audio/{year_month}/{unique_filename}"
        elif instance.media_type == "archive":
            return f"archives/{year_month}/{unique_filename}"
        elif instance.media_type == "document":
            return f"documents/{year_month}/{unique_filename}"

    return f"other/{year_month}/{unique_filename}"


class MediaFolder(BaseModel):
    """
    Dossiers pour organiser les médias
    Similaire aux dossiers dans WordPress Media Library
    """

    name = models.CharField(max_length=100, help_text="Nom du dossier", db_index=True)

    slug = models.SlugField(
        max_length=120, unique=True, help_text="Identifiant unique du dossier"
    )

    parent = models.ForeignKey(
        "self",
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name="subfolders",
        help_text="Dossier parent pour l'organisation hiérarchique",
    )

    description = models.TextField(blank=True, help_text="Description du dossier")

    # Permissions
    is_public = models.BooleanField(
        default=True, help_text="Dossier accessible publiquement"
    )

    # Statistiques
    files_count = models.PositiveIntegerField(
        default=0, help_text="Nombre de fichiers dans ce dossier"
    )

    class Meta:
        db_table = "media_folders"
        verbose_name = "3.1 - Dossier Média"
        verbose_name_plural = "3.1 - Dossiers Médias"
        ordering = ["name"]
        indexes = [
            models.Index(fields=["parent", "name"]),
            models.Index(fields=["is_public", "is_active"]),
        ]

    def __str__(self):
        if self.parent:
            return f"{self.parent.name}/{self.name}"
        return self.name

    def get_full_path(self):
        """Retourne le chemin complet du dossier"""
        if self.parent:
            return f"{self.parent.get_full_path()}/{self.name}"
        return self.name

    def update_files_count(self):
        """Met à jour le compteur de fichiers"""
        self.files_count = self.media_files.filter(is_active=True).count()
        self.save(update_fields=["files_count"])


class MediaFile(BaseModel):
    """
    Fichier média principal
    Équivalent aux attachments WordPress avec plus de fonctionnalités
    """

    class MediaType(models.TextChoices):
        IMAGE = "image", "Image"
        VIDEO = "video", "Vidéo"
        AUDIO = "audio", "Audio"
        DOCUMENT = "document", "Document"
        ARCHIVE = "archive", "Archive"
        OTHER = "other", "Autre"

    # Informations de base
    title = models.CharField(
        max_length=200, help_text="Titre du fichier média", db_index=True
    )

    description = models.TextField(blank=True, help_text="Description du fichier")

    media_type = models.CharField(
        max_length=10,
        choices=MediaType.choices,
        help_text="Type de média",
        db_index=True,
    )

    # Organisation
    folder = models.ForeignKey(
        MediaFolder,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="media_files",
        help_text="Dossier contenant ce média",
    )

    # Tags pour la recherche
    tags = models.CharField(
        max_length=500,
        blank=True,
        help_text="Tags séparés par des virgules pour la recherche",
    )

    # Fichier - Support multi-environnement
    if CLOUDINARY_AVAILABLE:
        file = CloudinaryField(
            "file", resource_type="auto", help_text="Fichier média (Cloudinary)"
        )
    else:
        file = models.FileField(
            upload_to=get_media_upload_path,
            validators=[validate_file_size],
            help_text="Fichier média (local/S3)",
        )

    # Informations techniques
    file_size = models.PositiveBigIntegerField(
        null=True, blank=True, help_text="Taille du fichier en bytes"
    )

    mime_type = models.CharField(
        max_length=100, blank=True, help_text="Type MIME du fichier"
    )

    # Métadonnées pour les images
    width = models.PositiveIntegerField(
        null=True, blank=True, help_text="Largeur en pixels (pour les images/vidéos)"
    )

    height = models.PositiveIntegerField(
        null=True, blank=True, help_text="Hauteur en pixels (pour les images/vidéos)"
    )

    # Métadonnées pour les médias temporels
    duration = models.PositiveIntegerField(
        null=True, blank=True, help_text="Durée en secondes (pour audio/vidéo)"
    )

    # SEO et accessibilité
    alt_text = models.CharField(
        max_length=255, blank=True, help_text="Texte alternatif pour l'accessibilité"
    )

    caption = models.TextField(blank=True, help_text="Légende du média")

    # Statut d'utilisation
    usage_count = models.PositiveIntegerField(
        default=0, help_text="Nombre d'utilisations de ce média"
    )

    last_used_at = models.DateTimeField(
        null=True, blank=True, help_text="Dernière utilisation du média"
    )

    # Permissions
    is_public = models.BooleanField(
        default=True, help_text="Fichier accessible publiquement"
    )

    class Meta:
        db_table = "media_files"
        verbose_name = "3.2 - Fichier Média"
        verbose_name_plural = "3.2 - Fichiers Médias"
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["media_type", "is_active"]),
            models.Index(fields=["folder", "media_type"]),
            models.Index(fields=["is_public", "is_active"]),
            models.Index(fields=["created_at", "media_type"]),
            models.Index(fields=["usage_count"]),
            models.Index(fields=["last_used_at"]),
        ]

    def __str__(self):
        return self.title

    def save(self, *args, **kwargs):
        """Override save pour déterminer automatiquement le type de média"""
        if self.file and not self.media_type:
            self.media_type = self._determine_media_type()

        # Extraire les métadonnées
        if self.file and not self.file_size:
            self._extract_metadata()

        super().save(*args, **kwargs)

        # Mettre à jour le compteur du dossier parent
        if self.folder:
            self.folder.update_files_count()

    def _determine_media_type(self):
        """Détermine automatiquement le type de média selon l'extension"""
        if not self.file:
            return self.MediaType.OTHER

        filename = str(self.file)
        ext = filename.split(".")[-1].lower() if "." in filename else ""

        if ext in ALLOWED_IMAGE_EXTENSIONS:
            return self.MediaType.IMAGE
        elif ext in ALLOWED_VIDEO_EXTENSIONS:
            return self.MediaType.VIDEO
        elif ext in ALLOWED_AUDIO_EXTENSIONS:
            return self.MediaType.AUDIO
        elif ext in ALLOWED_DOCUMENT_EXTENSIONS:
            return self.MediaType.DOCUMENT
        elif ext in ALLOWED_ARCHIVE_EXTENSIONS:
            return self.MediaType.ARCHIVE
        else:
            return self.MediaType.OTHER

    def _extract_metadata(self):
        """Extrait les métadonnées du fichier"""
        if not self.file:
            return

        try:
            # Taille du fichier
            if hasattr(self.file, "size"):
                self.file_size = self.file.size

            # Pour les images, extraire les dimensions
            if self.media_type == self.MediaType.IMAGE:
                self._extract_image_metadata()

        except Exception as e:
            logger.warning(f"Erreur lors de l'extraction des métadonnées: {e}")

    def _extract_image_metadata(self):
        """Extrait les métadonnées spécifiques aux images"""
        try:
            if CLOUDINARY_AVAILABLE and hasattr(self.file, "width"):
                self.width = self.file.width
                self.height = self.file.height
            else:
                # Pour les fichiers locaux, utiliser Pillow
                try:
                    from PIL import Image

                    with Image.open(self.file) as img:
                        self.width, self.height = img.size
                except ImportError:
                    logger.warning(
                        "Pillow non disponible pour l'extraction des métadonnées d'image"
                    )
                except Exception as e:
                    logger.warning(
                        f"Erreur lors de l'extraction des métadonnées d'image: {e}"
                    )
        except Exception as e:
            logger.warning(f"Erreur lors de l'extraction des métadonnées d'image: {e}")

    @property
    def file_url(self):
        """URL d'accès au fichier"""
        if self.file:
            return self.file.url
        return ""

    @property
    def thumbnail_url(self):
        """URL de la miniature (pour les images)"""
        if self.media_type == self.MediaType.IMAGE and self.file:
            if CLOUDINARY_AVAILABLE:
                # Transformation Cloudinary pour miniature
                return self.file.build_url(width=150, height=150, crop="fill")
            else:
                # Pour les fichiers locaux, retourner l'URL normale
                return self.file_url
        return ""

    @property
    def large_url(self):
        """URL de la version grande (pour les images)"""
        if self.media_type == self.MediaType.IMAGE and self.file:
            if CLOUDINARY_AVAILABLE:
                return self.file.build_url(
                    width=1200, quality="auto", fetch_format="auto"
                )
            else:
                return self.file_url
        return ""

    def get_file_extension(self):
        """Retourne l'extension du fichier"""
        if self.file:
            filename = str(self.file)
            return filename.split(".")[-1].lower() if "." in filename else ""
        return ""

    def get_file_size_formatted(self):
        """Retourne la taille du fichier formatée"""
        if not self.file_size:
            return "Taille inconnue"

        size = self.file_size
        if size < 1024:
            return f"{size} B"
        elif size < 1024 * 1024:
            return f"{size // 1024} KB"
        else:
            return f"{size // (1024 * 1024)} MB"

    def is_image(self):
        """Vérifie si le fichier est une image"""
        return self.media_type == self.MediaType.IMAGE

    def is_video(self):
        """Vérifie si le fichier est une vidéo"""
        return self.media_type == self.MediaType.VIDEO

    def is_audio(self):
        """Vérifie si le fichier est un audio"""
        return self.media_type == self.MediaType.AUDIO

    def increment_usage(self):
        """Incrémente le compteur d'utilisation"""
        self.usage_count += 1
        self.last_used_at = timezone.now()
        self.save(update_fields=["usage_count", "last_used_at"])

    def get_tags_list(self):
        """Retourne la liste des tags"""
        if self.tags:
            return [tag.strip() for tag in self.tags.split(",") if tag.strip()]
        return []

    def add_tag(self, tag):
        """Ajoute un tag"""
        tags_list = self.get_tags_list()
        if tag not in tags_list:
            tags_list.append(tag)
            self.tags = ", ".join(tags_list)
            self.save(update_fields=["tags"])

    def remove_tag(self, tag):
        """Supprime un tag"""
        tags_list = self.get_tags_list()
        if tag in tags_list:
            tags_list.remove(tag)
            self.tags = ", ".join(tags_list)
            self.save(update_fields=["tags"])


class MediaUsage(BaseModel):
    """
    Trace l'utilisation des médias dans l'application
    Permet de savoir où et comment chaque média est utilisé
    """

    media_file = models.ForeignKey(
        MediaFile,
        on_delete=models.CASCADE,
        related_name="usages",
        help_text="Fichier média utilisé",
    )

    # Où est utilisé le média
    content_type = models.ForeignKey(
        ContentType,
        on_delete=models.CASCADE,
        help_text="Type de contenu utilisant ce média",
    )
    object_id = models.CharField(
        max_length=50, help_text="ID de l'objet utilisant ce média"
    )
    content_object = GenericForeignKey("content_type", "object_id")

    # Contexte d'utilisation
    field_name = models.CharField(
        max_length=100, blank=True, help_text="Nom du champ utilisant ce média"
    )

    usage_type = models.CharField(
        max_length=50,
        choices=[
            ("featured_image", "Image à la une"),
            ("gallery", "Galerie"),
            ("attachment", "Pièce jointe"),
            ("content_image", "Image dans le contenu"),
            ("avatar", "Avatar"),
            ("background", "Image de fond"),
            ("other", "Autre"),
        ],
        default="other",
        help_text="Type d'utilisation",
    )

    class Meta:
        db_table = "media_usage"
        verbose_name = "3.3 - Utilisation Média"
        verbose_name_plural = "3.3 - Utilisations Médias"
        unique_together = [["media_file", "content_type", "object_id", "field_name"]]
        indexes = [
            models.Index(fields=["content_type", "object_id"]),
            models.Index(fields=["media_file", "usage_type"]),
        ]

    def __str__(self):
        return f"{self.media_file.title} utilisé dans {self.content_object}"

    def save(self, *args, **kwargs):
        """Override save pour mettre à jour les statistiques du média"""
        super().save(*args, **kwargs)
        self.media_file.increment_usage()
