"""
Classes de base et filtres réutilisables pour l'administration Django.

Ce module contient les composants partagés entre les différents admins:
- Filtres personnalisés (StatutTraitementFilter, DateImportationFilter)
- Classes de base pour les ModelAdmin
- Méthodes utilitaires communes
"""

from django.contrib import admin
from django.contrib.admin import SimpleListFilter
from django.utils import timezone
from django.utils.html import format_html
from django.utils.translation import gettext_lazy as _


class StatutTraitementFilter(SimpleListFilter):
    """Filtre personnalisé pour le statut de traitement."""

    title = _("Statut de traitement")
    parameter_name = "statut_traitement"

    def lookups(self, request, model_admin):
        return [
            ("en_attente", _("En attente")),
            ("traite", _("Traité")),
            ("erreur", _("Erreur")),
        ]

    def queryset(self, request, queryset):
        if self.value():
            return queryset.filter(statut_traitement=self.value())
        return queryset


class DateImportationFilter(SimpleListFilter):
    """Filtre par période d'importation."""

    title = _("Période d'importation")
    parameter_name = "periode_import"

    def lookups(self, request, model_admin):
        return [
            ("today", _("Aujourd'hui")),
            ("week", _("Cette semaine")),
            ("month", _("Ce mois")),
            ("older", _("Plus ancien")),
        ]

    def queryset(self, request, queryset):
        now = timezone.now()
        if self.value() == "today":
            return queryset.filter(date_importation__date=now.date())
        elif self.value() == "week":
            week_ago = now - timezone.timedelta(days=7)
            return queryset.filter(date_importation__gte=week_ago)
        elif self.value() == "month":
            month_ago = now - timezone.timedelta(days=30)
            return queryset.filter(date_importation__gte=month_ago)
        elif self.value() == "older":
            month_ago = now - timezone.timedelta(days=30)
            return queryset.filter(date_importation__lt=month_ago)
        return queryset


class BaseImportAdmin(admin.ModelAdmin):
    """
    Classe de base pour tous les admins d'import.
    
    Fournit les fonctionnalités communes:
    - Filtres standard (statut traitement, date importation)
    - Actions de masse (marquer traité, erreur, réinitialiser)
    - Affichage coloré du statut
    - Champs readonly communs
    """

    # Filtres par défaut pour tous les imports
    list_filter = [
        StatutTraitementFilter,
        DateImportationFilter,
    ]

    # Champs readonly communs
    readonly_fields = [
        "date_importation",
        "fichier_source",
        "ligne_source",
    ]

    # Tri par défaut
    ordering = ["-date_importation"]

    # Actions communes
    actions = ["marquer_comme_traite", "marquer_comme_erreur", "reinitialiser_statut"]

    def statut_traitement_display(self, obj):
        """Affichage coloré du statut de traitement."""
        colors = {
            "en_attente": "#ffc107",
            "traite": "#28a745",
            "erreur": "#dc3545",
        }
        color = colors.get(obj.statut_traitement, "#6c757d")
        return format_html(
            '<span style="color: {}; font-weight: bold;">●</span> {}',
            color,
            obj.get_statut_traitement_display(),
        )

    statut_traitement_display.short_description = _("Statut")
    statut_traitement_display.admin_order_field = "statut_traitement"

    def marquer_comme_traite(self, request, queryset):
        """Action pour marquer comme traité."""
        count = queryset.update(statut_traitement="traite")
        model_name = queryset.model._meta.verbose_name_plural
        self.message_user(request, f"{count} {model_name} marqué(s) comme traité(s).")

    marquer_comme_traite.short_description = _("Marquer comme traité")

    def marquer_comme_erreur(self, request, queryset):
        """Action pour marquer comme erreur."""
        count = queryset.update(statut_traitement="erreur")
        model_name = queryset.model._meta.verbose_name_plural
        self.message_user(request, f"{count} {model_name} marqué(s) en erreur.")

    marquer_comme_erreur.short_description = _("Marquer en erreur")

    def reinitialiser_statut(self, request, queryset):
        """Action pour réinitialiser le statut."""
        count = queryset.update(statut_traitement="en_attente", notes_erreur="")
        model_name = queryset.model._meta.verbose_name_plural
        self.message_user(request, f"{count} {model_name} réinitialisé(s).")

    reinitialiser_statut.short_description = _("Réinitialiser le statut")


# Constantes réutilisables pour les couleurs
STATUT_COLORS = {
    "en_attente": "#ffc107",  # Jaune
    "traite": "#28a745",  # Vert
    "erreur": "#dc3545",  # Rouge
}

PAIEMENT_COLORS = {
    "Payé": "#28a745",  # Vert
    "Authorized": "#17a2b8",  # Bleu
    "Captured": "#28a745",  # Vert
    "Refunded": "#fd7e14",  # Orange
    "Remboursé": "#fd7e14",  # Orange
    "Canceled": "#dc3545",  # Rouge
    "Annulé": "#dc3545",  # Rouge
    "Pending": "#ffc107",  # Jaune
    "En attente": "#ffc107",  # Jaune
    "Refusé": "#dc3545",  # Rouge
}

ADHERENT_STATUT_COLORS = {
    "AC": "#28a745",  # Vert - Actif
    "IN": "#6c757d",  # Gris - Inactif
    "DE": "#dc3545",  # Rouge - Démission
    "SU": "#fd7e14",  # Orange - Suspendu
    "AT": "#ffc107",  # Jaune - En attente
    "NV": "#17a2b8",  # Bleu - Nouveau
}
