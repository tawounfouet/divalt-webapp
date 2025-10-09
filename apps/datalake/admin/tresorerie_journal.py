"""
Administration pour le journal de trésorerie.
"""

from django.contrib import admin
from django.utils.html import format_html
from django.utils.translation import gettext_lazy as _

from apps.datalake.models import TresorerieJournal
from .base import BaseImportAdmin, ADHERENT_STATUT_COLORS


@admin.register(TresorerieJournal)
class TresorerieJournalAdmin(BaseImportAdmin):
    """Administration du journal de trésorerie."""

    list_display = [
        "id",
        "prenom",
        "nom",
        "statut_display",
        "email_divalt",
        "annee_premiere_adhesion",
        "id_divalt",
        "est_dans_microsoft_display",
        "statut_traitement_display",
        "date_importation",
    ]

    list_filter = BaseImportAdmin.list_filter + [
        "statut",
        "annee_premiere_adhesion",
        "annee_demission",
    ]

    search_fields = [
        "nom",
        "prenom",
        "email",
        "email_divalt",
        "id_divalt",
        "id_objet_microsoft",
        "telephone",
    ]

    ordering = ["-date_importation", "nom", "prenom"]

    fieldsets = (
        (
            _("Informations d'importation"),
            {
                "fields": (
                    "date_importation",
                    "fichier_source",
                    "ligne_source",
                    "statut_traitement",
                    "notes_erreur",
                )
            },
        ),
        (
            _("Identité"),
            {
                "fields": (
                    "prenom",
                    "nom",
                    "statut",
                    "commentaires",
                )
            },
        ),
        (
            _("Dates clés"),
            {
                "fields": (
                    "annee_premiere_adhesion",
                    "annee_demission",
                )
            },
        ),
        (
            _("Coordonnées"),
            {
                "fields": (
                    "telephone",
                    "email",
                )
            },
        ),
        (
            _("Identité Microsoft"),
            {
                "fields": (
                    "id_objet_microsoft",
                    "nom_microsoft",
                    "prenom_microsoft",
                    "email_divalt",
                ),
                "classes": ("collapse",),
            },
        ),
        (
            _("Identifiants Divalt"),
            {
                "fields": (
                    "id_divalt",
                    "id_annee",
                    "id_rang",
                    "id_rang2",
                    "id_trigram",
                ),
                "classes": ("collapse",),
                "description": _("Identifiants générés automatiquement ou importés"),
            },
        ),
    )

    def statut_display(self, obj):
        """Affichage coloré du statut de l'adhérent."""
        color = ADHERENT_STATUT_COLORS.get(obj.statut, "#6c757d")
        label = obj.get_statut_display() if obj.statut else "-"
        return format_html(
            '<span style="color: {}; font-weight: bold;">●</span> {}',
            color,
            label,
        )

    statut_display.short_description = _("Statut adhérent")
    statut_display.admin_order_field = "statut"

    def est_dans_microsoft_display(self, obj):
        """Affichage de la présence dans Microsoft."""
        if obj.est_dans_microsoft:
            return format_html('<span style="color: #28a745;">✓ MS</span>')
        else:
            return format_html('<span style="color: #6c757d;">-</span>')

    est_dans_microsoft_display.short_description = _("MS")
    est_dans_microsoft_display.admin_order_field = "id_objet_microsoft"
