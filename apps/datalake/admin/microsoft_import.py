"""
Administration pour les imports Microsoft 365.
"""

from django.contrib import admin
from django.utils.html import format_html
from django.utils.translation import gettext_lazy as _

from apps.datalake.models import MicrosoftImport
from .base import BaseImportAdmin


@admin.register(MicrosoftImport)
class MicrosoftImportAdmin(BaseImportAdmin):
    """Administration des imports Microsoft 365."""

    list_display = [
        "id",
        "nom_utilisateur_principal",
        "prenom",
        "nom",
        "nom_complet",
        "compte_actif_display",
        "statut_traitement_display",
        "date_importation",
        "actions_rapides",
    ]

    list_filter = BaseImportAdmin.list_filter + [
        "dir_sync_enabled",
        "bloquer_informations_identification",
        "mot_passe_expire_jamais",
        "langue_par_defaut",
        "country_or_region",
    ]

    search_fields = [
        "nom_utilisateur_principal",
        "nom_complet",
        "prenom",
        "nom",
        "id_objet",
        "titre",
        "service",
        "nom_entreprise",
    ]

    readonly_fields = BaseImportAdmin.readonly_fields + [
        "id_objet",
        "date_creation",
    ]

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
            _("Identifiants Microsoft"),
            {
                "fields": (
                    "nom_utilisateur_principal",
                    "id_objet",
                    "nom_complet",
                    "prenom",
                    "nom",
                )
            },
        ),
        (
            _("Informations organisationnelles"),
            {
                "fields": (
                    "titre",
                    "service",
                    "position_defaut_donnees",
                    "lieu_utilisation",
                )
            },
        ),
        (
            _("Localisation"),
            {
                "fields": (
                    "ville",
                    "country_or_region",
                    "bureau",
                    "state_or_province",
                    "code_postal",
                    "adresse_postale",
                ),
                "classes": ("collapse",),
            },
        ),
        (
            _("Contact"),
            {
                "fields": (
                    "telephone_mobile",
                    "numero_telephone",
                    "telecopie",
                    "adresses_proxy",
                ),
                "classes": ("collapse",),
            },
        ),
        (
            _("Paramètres de compte"),
            {
                "fields": (
                    "dir_sync_enabled",
                    "bloquer_informations_identification",
                    "mot_passe_expire_jamais",
                    "langue_par_defaut",
                    "licences",
                ),
                "classes": ("collapse",),
            },
        ),
        (
            _("Dates importantes"),
            {
                "fields": (
                    "date_creation",
                    "horodatage_suppression_reversible",
                    "heure_derniere_synchronisation_annuaire",
                    "horodatage_dernier_changement_mot_passe",
                ),
                "classes": ("collapse",),
            },
        ),
    )

    def compte_actif_display(self, obj):
        """Affichage de l'état du compte."""
        if obj.compte_actif:
            return format_html('<span style="color: #28a745;">✓ Actif</span>')
        else:
            return format_html('<span style="color: #dc3545;">✗ Supprimé</span>')

    compte_actif_display.short_description = _("État du compte")
    compte_actif_display.admin_order_field = "horodatage_suppression_reversible"

    def actions_rapides(self, obj):
        """Boutons d'actions rapides."""
        actions = []

        if obj.statut_traitement == "en_attente":
            actions.append(
                '<a class="button" href="#" onclick="return false;" '
                'style="background: #28a745; color: white; padding: 2px 8px; '
                'text-decoration: none; border-radius: 3px; font-size: 11px;">Traiter</a>'
            )

        if obj.a_licences:
            licences_count = len(obj.get_licences_list())
            actions.append(
                f'<span style="color: #17a2b8; font-size: 11px;">📜 {licences_count} licence(s)</span>'
            )

        if obj.dir_sync_enabled:
            actions.append(
                '<span style="color: #28a745; font-size: 11px;">🔄 Sync AD</span>'
            )

        return format_html(" ".join(actions)) if actions else "-"

    actions_rapides.short_description = _("Actions")
