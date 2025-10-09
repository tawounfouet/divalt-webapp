"""
Administration pour les paiements HelloAsso (export CSV).
"""

from django.contrib import admin
from django.utils.html import format_html
from django.utils.translation import gettext_lazy as _

from apps.datalake.models import HelloAssoPayment
from .base import BaseImportAdmin, PAIEMENT_COLORS


@admin.register(HelloAssoPayment)
class HelloAssoPaymentAdmin(BaseImportAdmin):
    """Administration des paiements HelloAsso (export CSV)."""

    list_display = [
        "id",
        "reference_paiement",
        "nom_complet_payeur_display",
        "email_payeur",
        "montant_total",
        "statut_paiement_display",
        "verse_display",
        "date_paiement",
        "campagne",
        "type_campagne",
        "statut_traitement_display",
        "date_importation",
    ]

    list_filter = BaseImportAdmin.list_filter + [
        "statut_paiement",
        "type_campagne",
        "type_paiement",
        "moyen_paiement",
        "verse",
    ]

    search_fields = [
        "reference_commande",
        "reference_paiement",
        "email_payeur",
        "nom_payeur",
        "prenom_payeur",
        "campagne",
        "raison_sociale",
        "siren",
    ]

    ordering = ["-date_paiement"]

    readonly_fields = BaseImportAdmin.readonly_fields + [
        "reference_paiement",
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
            _("Identifiants de transaction"),
            {
                "fields": (
                    "reference_commande",
                    "reference_paiement",
                )
            },
        ),
        (
            _("Montants"),
            {
                "fields": (
                    "montant_total",
                    "montant_tarif",
                    "montant_options",
                    "don_supplementaire",
                    "code_promo",
                    "montant_code_promo",
                )
            },
        ),
        (
            _("Paiement"),
            {
                "fields": (
                    "date_paiement",
                    "statut_paiement",
                    "moyen_paiement",
                    "verse",
                    "date_versement",
                )
            },
        ),
        (
            _("Informations du payeur"),
            {
                "fields": (
                    "nom_payeur",
                    "prenom_payeur",
                    "email_payeur",
                    "date_naissance",
                )
            },
        ),
        (
            _("Adresse du payeur"),
            {
                "fields": (
                    "adresse_payeur",
                    "code_postal_payeur",
                    "ville_payeur",
                    "pays_payeur",
                ),
                "classes": ("collapse",),
            },
        ),
        (
            _("Informations entreprise"),
            {
                "fields": (
                    "raison_sociale",
                    "siren",
                    "forme_juridique",
                ),
                "classes": ("collapse",),
            },
        ),
        (
            _("Campagne HelloAsso"),
            {
                "fields": (
                    "campagne",
                    "type_campagne",
                    "type_paiement",
                )
            },
        ),
        (
            _("Documents"),
            {
                "fields": (
                    "url_attestation",
                    "recu_fiscal",
                    "numero_recu",
                    "commentaire",
                ),
                "classes": ("collapse",),
            },
        ),
    )

    def nom_complet_payeur_display(self, obj):
        """Affichage du nom complet du payeur."""
        return obj.nom_complet_payeur

    nom_complet_payeur_display.short_description = _("Payeur")
    nom_complet_payeur_display.admin_order_field = "nom_payeur"

    def statut_paiement_display(self, obj):
        """Affichage coloré du statut de paiement."""
        color = PAIEMENT_COLORS.get(obj.statut_paiement, "#6c757d")
        return format_html(
            '<span style="color: {}; font-weight: bold;">●</span> {}',
            color,
            obj.statut_paiement if obj.statut_paiement else "-",
        )

    statut_paiement_display.short_description = _("Statut paiement")
    statut_paiement_display.admin_order_field = "statut_paiement"

    def verse_display(self, obj):
        """Affichage de l'état du versement."""
        if obj.paiement_verse:
            return format_html(
                '<span style="color: #28a745;">✓ Versé le {}</span>',
                obj.date_versement.strftime("%d/%m/%Y") if obj.date_versement else "?",
            )
        elif obj.verse:
            return format_html('<span style="color: #ffc107;">En cours</span>')
        else:
            return format_html('<span style="color: #6c757d;">Non versé</span>')

    verse_display.short_description = _("Versement")
    verse_display.admin_order_field = "verse"
