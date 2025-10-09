from django.contrib import admin
from django.utils.translation import gettext_lazy as _
from django.utils.html import format_html
from django.urls import reverse
from django.utils.safestring import mark_safe
from django.contrib.admin import SimpleListFilter
from django.db.models import Count, Q
from django.utils import timezone

from .models import (
    FormulaireImport,
    HelloAssoImport,
    HelloAssoPayment,
    MicrosoftImport,
    TresorerieJournal,
)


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


@admin.register(FormulaireImport)
class FormulaireImportAdmin(admin.ModelAdmin):
    """Administration des imports de formulaires d'adhésion."""

    list_display = [
        "id",
        "adresse_messagerie",
        "nom",
        "prenoms",
        "ville_residence",
        "statut_traitement_display",
        "date_importation",
        "fichier_source",
        "actions_rapides",
    ]

    list_filter = [
        StatutTraitementFilter,
        DateImportationFilter,
        "pays_residence",
        "consentement_collecte_donnees",
        "recommande_par_quelquun",
        "rejoint_suite_evenement",
    ]

    search_fields = [
        "adresse_messagerie",
        "adresse_mail_personnelle",
        "nom",
        "prenoms",
        "noms",
        "nom_entreprise",
        "reference_paiement",
    ]

    ordering = ["-date_importation"]

    readonly_fields = [
        "date_importation",
        "fichier_source",
        "ligne_source",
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
            _("Identité et contact"),
            {
                "fields": (
                    "adresse_messagerie",
                    "adresse_mail_personnelle",
                    "civilite",
                    "prenoms",
                    "noms",
                    "nom",
                    "date_naissance",
                )
            },
        ),
        (
            _("Localisation"),
            {
                "fields": (
                    "pays_origine",
                    "nationalite_1",
                    "nationalite_2",
                    "nationalite_3",
                    "pays_residence",
                    "departement_residence",
                    "ville_residence",
                    "adresse_postale",
                ),
                "classes": ("collapse",),
            },
        ),
        (
            _("Contact"),
            {
                "fields": (
                    "numero_telephone_principal",
                    "numero_whatsapp",
                    "autre_numero_telephone",
                    "compte_linkedin",
                    "compte_facebook",
                    "compte_instagram",
                    "compte_twitter",
                ),
                "classes": ("collapse",),
            },
        ),
        (
            _("Adhésion et motivation"),
            {
                "fields": (
                    "recommande_par_quelquun",
                    "nom_prenom_recommandant",
                    "rejoint_suite_evenement",
                    "nom_evenement",
                    "equipes_souhaitees",
                    "motivations_rejoindre",
                    "centres_interets",
                ),
                "classes": ("collapse",),
            },
        ),
        (
            _("Informations professionnelles"),
            {
                "fields": (
                    "statut_actuel",
                    "secteurs_activites",
                    "nom_entreprise",
                    "poste_occupe",
                    "activite_annexe",
                    "domaines_etude_professionnel",
                    "trois_dernieres_ecoles",
                    "trois_derniers_diplomes",
                ),
                "classes": ("collapse",),
            },
        ),
        (
            _("Paiement et consentement"),
            {
                "fields": (
                    "canal_paiement_adhesion",
                    "reference_paiement",
                    "consentement_collecte_donnees",
                ),
                "classes": ("collapse",),
            },
        ),
    )

    actions = ["marquer_comme_traite", "marquer_comme_erreur", "reinitialiser_statut"]

    def statut_traitement_display(self, obj):
        """Affichage coloré du statut de traitement."""
        colors = {
            "en_attente": "#ffc107",  # Jaune
            "traite": "#28a745",  # Vert
            "erreur": "#dc3545",  # Rouge
        }
        color = colors.get(obj.statut_traitement, "#6c757d")
        return format_html(
            '<span style="color: {}; font-weight: bold;">●</span> {}',
            color,
            obj.get_statut_traitement_display(),
        )

    statut_traitement_display.short_description = _("Statut")
    statut_traitement_display.admin_order_field = "statut_traitement"

    def actions_rapides(self, obj):
        """Boutons d'actions rapides."""
        if obj.statut_traitement == "en_attente":
            return format_html(
                '<a class="button" href="#" onclick="return false;" style="background: #28a745; color: white; padding: 2px 8px; text-decoration: none; border-radius: 3px; font-size: 11px;">Traiter</a>'
            )
        elif obj.statut_traitement == "erreur":
            return format_html(
                '<a class="button" href="#" onclick="return false;" style="background: #ffc107; color: black; padding: 2px 8px; text-decoration: none; border-radius: 3px; font-size: 11px;">Reprendre</a>'
            )
        return format_html('<span style="color: #28a745;">✓ Traité</span>')

    actions_rapides.short_description = _("Actions")

    def marquer_comme_traite(self, request, queryset):
        """Action pour marquer comme traité."""
        count = queryset.update(statut_traitement="traite")
        self.message_user(request, f"{count} import(s) marqué(s) comme traité(s).")

    marquer_comme_traite.short_description = _("Marquer comme traité")

    def marquer_comme_erreur(self, request, queryset):
        """Action pour marquer comme erreur."""
        count = queryset.update(statut_traitement="erreur")
        self.message_user(request, f"{count} import(s) marqué(s) en erreur.")

    marquer_comme_erreur.short_description = _("Marquer en erreur")

    def reinitialiser_statut(self, request, queryset):
        """Action pour réinitialiser le statut."""
        count = queryset.update(statut_traitement="en_attente", notes_erreur="")
        self.message_user(request, f"{count} import(s) réinitialisé(s).")

    reinitialiser_statut.short_description = _("Réinitialiser le statut")


@admin.register(HelloAssoImport)
class HelloAssoImportAdmin(admin.ModelAdmin):
    """Administration des imports HelloAsso."""

    list_display = [
        "id",
        "adresse_de_messagerie",
        "nom_payeur",
        "montant_paiement",
        "statut_paiement_display",
        "date_paiement",
        "statut_traitement_display",
        "date_importation",
        "actions_rapides",
    ]

    list_filter = [
        StatutTraitementFilter,
        DateImportationFilter,
        "statut_paiement",
        "mode_paiement",
        "type_adhesion",
        "renouvellement",
        "devise_paiement",
    ]

    search_fields = [
        "adresse_de_messagerie",
        "adresse_mail_personnelle",
        "payment_id",
        "reference_paiement",
        "nom_payeur",
        "email_payeur",
        "prenoms",
        "noms",
    ]

    ordering = ["-date_importation", "-date_paiement"]

    readonly_fields = [
        "date_importation",
        "fichier_source",
        "ligne_source",
        "payment_id",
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
                    "source_data_formulaire",
                )
            },
        ),
        (
            _("Paiement HelloAsso"),
            {
                "fields": (
                    "payment_id",
                    "montant_paiement",
                    "devise_paiement",
                    "statut_paiement",
                    "mode_paiement",
                    "date_paiement",
                    "nom_payeur",
                    "email_payeur",
                    "reference_paiement",
                )
            },
        ),
        (
            _("Adhésion"),
            {
                "fields": (
                    "type_adhesion",
                    "duree_adhesion",
                    "date_debut_adhesion",
                    "date_fin_adhesion",
                    "renouvellement",
                    "canal_adhesion",
                )
            },
        ),
        (
            _("Identité"),
            {
                "fields": (
                    "adresse_de_messagerie",
                    "adresse_mail_personnelle",
                    "civilite",
                    "prenoms",
                    "noms",
                    "date_de_naissance",
                ),
                "classes": ("collapse",),
            },
        ),
        (
            _("Localisation"),
            {
                "fields": (
                    "pays_d_origine",
                    "nationalite_1",
                    "nationalite_2",
                    "nationalite_3",
                    "pays_de_residence",
                    "departement_de_residence",
                    "ville_de_residence",
                    "adresse_postale",
                ),
                "classes": ("collapse",),
            },
        ),
        (
            _("Contact et réseaux"),
            {
                "fields": (
                    "numero_de_telephone_principal",
                    "numero_telephone_whatsapp",
                    "autre_numero_de_telephone",
                    "compte_linkedin",
                    "compte_facebook",
                    "compte_instagram",
                    "compte_twitter",
                ),
                "classes": ("collapse",),
            },
        ),
        (
            _("Motivations et intérêts"),
            {
                "fields": (
                    "recommande_par_quelquun",
                    "nom_et_prenom_recommandation",
                    "rejoint_suite_a_evenement",
                    "nom_evenement",
                    "equipes_souhaitees",
                    "motivations",
                    "centres_interets",
                    "consentement",
                ),
                "classes": ("collapse",),
            },
        ),
        (
            _("Informations professionnelles"),
            {
                "fields": (
                    "statut_actuel",
                    "secteurs_activites",
                    "nom_entreprise",
                    "poste_actuel",
                    "activite_annexe",
                    "domaines_etudes",
                    "derniers_ecoles",
                    "derniers_diplomes",
                ),
                "classes": ("collapse",),
            },
        ),
    )

    actions = ["marquer_comme_traite", "marquer_comme_erreur", "reinitialiser_statut"]

    def statut_paiement_display(self, obj):
        """Affichage coloré du statut de paiement."""
        colors = {
            "Authorized": "#17a2b8",  # Bleu
            "Captured": "#28a745",  # Vert
            "Refunded": "#fd7e14",  # Orange
            "Canceled": "#dc3545",  # Rouge
            "Pending": "#ffc107",  # Jaune
        }
        color = colors.get(obj.statut_paiement, "#6c757d")
        return format_html(
            '<span style="color: {}; font-weight: bold;">●</span> {}',
            color,
            obj.get_statut_paiement_display() if obj.statut_paiement else "-",
        )

    statut_paiement_display.short_description = _("Paiement")
    statut_paiement_display.admin_order_field = "statut_paiement"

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

    def actions_rapides(self, obj):
        """Boutons d'actions rapides."""
        actions = []
        if obj.statut_traitement == "en_attente":
            actions.append(
                '<a class="button" href="#" onclick="return false;" style="background: #28a745; color: white; padding: 2px 8px; text-decoration: none; border-radius: 3px; font-size: 11px;">Traiter</a>'
            )

        if obj.paiement_valide:
            actions.append(
                '<span style="color: #28a745; font-size: 11px;">💳 Payé</span>'
            )

        if obj.adhesion_active:
            actions.append(
                '<span style="color: #17a2b8; font-size: 11px;">📅 Actif</span>'
            )

        return format_html(" ".join(actions)) if actions else "-"

    actions_rapides.short_description = _("Actions")

    def marquer_comme_traite(self, request, queryset):
        count = queryset.update(statut_traitement="traite")
        self.message_user(
            request, f"{count} import(s) HelloAsso marqué(s) comme traité(s)."
        )

    marquer_comme_traite.short_description = _("Marquer comme traité")

    def marquer_comme_erreur(self, request, queryset):
        count = queryset.update(statut_traitement="erreur")
        self.message_user(request, f"{count} import(s) HelloAsso marqué(s) en erreur.")

    marquer_comme_erreur.short_description = _("Marquer en erreur")

    def reinitialiser_statut(self, request, queryset):
        count = queryset.update(statut_traitement="en_attente", notes_erreur="")
        self.message_user(request, f"{count} import(s) HelloAsso réinitialisé(s).")

    reinitialiser_statut.short_description = _("Réinitialiser le statut")


@admin.register(HelloAssoPayment)
class HelloAssoPaymentAdmin(admin.ModelAdmin):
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

    list_filter = [
        StatutTraitementFilter,
        DateImportationFilter,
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

    readonly_fields = [
        "date_importation",
        "fichier_source",
        "ligne_source",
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

    actions = ["marquer_comme_traite", "marquer_comme_erreur", "reinitialiser_statut"]

    def nom_complet_payeur_display(self, obj):
        """Affichage du nom complet du payeur."""
        return obj.nom_complet_payeur

    nom_complet_payeur_display.short_description = _("Payeur")
    nom_complet_payeur_display.admin_order_field = "nom_payeur"

    def statut_paiement_display(self, obj):
        """Affichage coloré du statut de paiement."""
        colors = {
            "Payé": "#28a745",  # Vert
            "Remboursé": "#fd7e14",  # Orange
            "Annulé": "#dc3545",  # Rouge
            "En attente": "#ffc107",  # Jaune
            "Refusé": "#dc3545",  # Rouge
        }
        color = colors.get(obj.statut_paiement, "#6c757d")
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
        count = queryset.update(statut_traitement="traite")
        self.message_user(
            request, f"{count} paiement(s) HelloAsso marqué(s) comme traité(s)."
        )

    marquer_comme_traite.short_description = _("Marquer comme traité")

    def marquer_comme_erreur(self, request, queryset):
        count = queryset.update(statut_traitement="erreur")
        self.message_user(
            request, f"{count} paiement(s) HelloAsso marqué(s) en erreur."
        )

    marquer_comme_erreur.short_description = _("Marquer en erreur")

    def reinitialiser_statut(self, request, queryset):
        count = queryset.update(statut_traitement="en_attente", notes_erreur="")
        self.message_user(request, f"{count} paiement(s) HelloAsso réinitialisé(s).")

    reinitialiser_statut.short_description = _("Réinitialiser le statut")


@admin.register(MicrosoftImport)
class MicrosoftImportAdmin(admin.ModelAdmin):
    """Administration des imports Microsoft 365."""

    list_display = [
        "id",
        "nom_utilisateur_principal",
        "prenom",
        "nom",
        "nom_complet",
        # "titre",
        # "service",
        "compte_actif_display",
        "statut_traitement_display",
        "date_importation",
        "actions_rapides",
    ]

    list_filter = [
        StatutTraitementFilter,
        DateImportationFilter,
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

    ordering = ["-date_importation"]

    readonly_fields = [
        "date_importation",
        "fichier_source",
        "ligne_source",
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

    actions = ["marquer_comme_traite", "marquer_comme_erreur", "reinitialiser_statut"]

    def compte_actif_display(self, obj):
        """Affichage de l'état du compte."""
        if obj.compte_actif:
            return format_html('<span style="color: #28a745;">✓ Actif</span>')
        else:
            return format_html('<span style="color: #dc3545;">✗ Supprimé</span>')

    compte_actif_display.short_description = _("État du compte")
    compte_actif_display.admin_order_field = "horodatage_suppression_reversible"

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

    def actions_rapides(self, obj):
        """Boutons d'actions rapides."""
        actions = []

        if obj.statut_traitement == "en_attente":
            actions.append(
                '<a class="button" href="#" onclick="return false;" style="background: #28a745; color: white; padding: 2px 8px; text-decoration: none; border-radius: 3px; font-size: 11px;">Traiter</a>'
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

    def marquer_comme_traite(self, request, queryset):
        count = queryset.update(statut_traitement="traite")
        self.message_user(
            request, f"{count} import(s) Microsoft marqué(s) comme traité(s)."
        )

    marquer_comme_traite.short_description = _("Marquer comme traité")

    def marquer_comme_erreur(self, request, queryset):
        count = queryset.update(statut_traitement="erreur")
        self.message_user(request, f"{count} import(s) Microsoft marqué(s) en erreur.")

    marquer_comme_erreur.short_description = _("Marquer en erreur")

    def reinitialiser_statut(self, request, queryset):
        count = queryset.update(statut_traitement="en_attente", notes_erreur="")
        self.message_user(request, f"{count} import(s) Microsoft réinitialisé(s).")

    reinitialiser_statut.short_description = _("Réinitialiser le statut")


@admin.register(TresorerieJournal)
class TresorerieJournalAdmin(admin.ModelAdmin):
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

    list_filter = [
        StatutTraitementFilter,
        DateImportationFilter,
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

    readonly_fields = [
        "date_importation",
        "fichier_source",
        "ligne_source",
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

    actions = ["marquer_comme_traite", "marquer_comme_erreur", "reinitialiser_statut"]

    def statut_display(self, obj):
        """Affichage coloré du statut de l'adhérent."""
        colors = {
            "AC": "#28a745",  # Vert - Actif
            "IN": "#6c757d",  # Gris - Inactif
            "DE": "#dc3545",  # Rouge - Démission
            "SU": "#fd7e14",  # Orange - Suspendu
            "AT": "#ffc107",  # Jaune - En attente
            "NV": "#17a2b8",  # Bleu - Nouveau
        }
        color = colors.get(obj.statut, "#6c757d")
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
        count = queryset.update(statut_traitement="traite")
        self.message_user(
            request, f"{count} entrée(s) de trésorerie marquée(s) comme traitée(s)."
        )

    marquer_comme_traite.short_description = _("Marquer comme traité")

    def marquer_comme_erreur(self, request, queryset):
        count = queryset.update(statut_traitement="erreur")
        self.message_user(
            request, f"{count} entrée(s) de trésorerie marquée(s) en erreur."
        )

    marquer_comme_erreur.short_description = _("Marquer en erreur")

    def reinitialiser_statut(self, request, queryset):
        count = queryset.update(statut_traitement="en_attente", notes_erreur="")
        self.message_user(request, f"{count} entrée(s) de trésorerie réinitialisée(s).")

    reinitialiser_statut.short_description = _("Réinitialiser le statut")
