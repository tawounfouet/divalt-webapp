from django.contrib import admin
from django.utils.translation import gettext_lazy as _
from django.utils.html import format_html
from django.urls import reverse
from django.utils.safestring import mark_safe
from django.contrib.admin import SimpleListFilter
from django.db.models import Count, Q
from django.utils import timezone

from .models import ProfilAdherent, ProfilAdherentHistorique


class StatutAdherentFilter(SimpleListFilter):
    """Filtre personnalisé pour le statut d'adhérent."""

    title = _("Statut d'adhérent")
    parameter_name = "statut_adherent"

    def lookups(self, request, model_admin):
        return ProfilAdherent.STATUT_ADHERENT_CHOICES

    def queryset(self, request, queryset):
        if self.value():
            return queryset.filter(statut_adherent=self.value())
        return queryset


class StatutPaiementFilter(SimpleListFilter):
    """Filtre personnalisé pour le statut de paiement."""

    title = _("Statut de paiement")
    parameter_name = "statut_paiement"

    def lookups(self, request, model_admin):
        return ProfilAdherent.STATUT_PAIEMENT_CHOICES

    def queryset(self, request, queryset):
        if self.value():
            return queryset.filter(statut_paiement=self.value())
        return queryset


class CompletudeProfillFilter(SimpleListFilter):
    """Filtre par niveau de complétude du profil."""

    title = _("Complétude du profil")
    parameter_name = "completude"

    def lookups(self, request, model_admin):
        return [
            ("faible", _("Faible (< 50%)")),
            ("moyenne", _("Moyenne (50-80%)")),
            ("elevee", _("Élevée (> 80%)")),
        ]

    def queryset(self, request, queryset):
        if self.value() == "faible":
            return queryset.filter(completude_profil__lt=50)
        elif self.value() == "moyenne":
            return queryset.filter(completude_profil__gte=50, completude_profil__lte=80)
        elif self.value() == "elevee":
            return queryset.filter(completude_profil__gt=80)
        return queryset


class ProfilAdherentHistoriqueInline(admin.TabularInline):
    """Inline pour afficher l'historique des modifications."""

    model = ProfilAdherentHistorique
    extra = 0
    readonly_fields = [
        "champ_modifie",
        "ancienne_valeur",
        "nouvelle_valeur",
        "source_modification",
        "date_modification",
        "modifie_par",
        "type_modification",
        "version_avant",
        "version_apres",
    ]
    fields = [
        "date_modification",
        "champ_modifie",
        "ancienne_valeur",
        "nouvelle_valeur",
        "source_modification",
        "modifie_par",
    ]
    ordering = ["-date_modification"]

    def has_add_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(ProfilAdherent)
class ProfilAdherentAdmin(admin.ModelAdmin):
    """Administration des profils d'adhérents consolidés."""

    list_display = [
        "id_divalt",
        "nom_complet_display",
        "adresse_mail_personnelle",
        "statut_adherent_display",
        "statut_paiement_display",
        "completude_display",
        "date_adhesion",
        "statut_validation_display",
        "actions_rapides",
    ]

    list_filter = [
        StatutAdherentFilter,
        StatutPaiementFilter,
        CompletudeProfillFilter,
        "statut_validation",
        "date_adhesion",
        "pays_residence",
        "secteur_activite",
        "source_creation",
    ]

    search_fields = [
        "id_divalt",
        "prenoms",
        "noms",
        "adresse_mail_personnelle",
        "entreprise",
        "nom_utilisateur_principal",
        "id_objet_microsoft",
    ]

    ordering = ["-date_creation"]

    readonly_fields = [
        "id_divalt",
        "date_creation",
        "date_derniere_mise_a_jour",
        "version",
        "completude_profil",
    ]

    fieldsets = (
        (
            _("Identification"),
            {
                "fields": (
                    "id_divalt",
                    "statut_adherent",
                    "date_adhesion",
                    "date_sortie",
                    "statut_validation",
                    "notes_validation",
                )
            },
        ),
        (
            _("Informations personnelles"),
            {
                "fields": (
                    "prenoms",
                    "noms",
                    "date_naissance",
                    "adresse_mail_personnelle",
                    "adresse_postale",
                ),
            },
        ),
        (
            _("Origines et nationalités"),
            {
                "fields": (
                    "pays_origine",
                    "nationalite_1",
                    "nationalite_2",
                    "nationalite_3",
                    "pays_residence",
                ),
                "classes": ("collapse",),
            },
        ),
        (
            _("Contact"),
            {
                "fields": (
                    "numero_telephone_principal",
                    "numero_telephone_whatsapp",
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
            _("Informations professionnelles"),
            {
                "fields": (
                    "statut_professionnel",
                    "secteur_activite",
                    "entreprise",
                    "poste_occupe",
                    "domaine_etude_professionnel",
                    "ecoles",
                    "diplomes",
                ),
                "classes": ("collapse",),
            },
        ),
        (
            _("Microsoft 365"),
            {
                "fields": (
                    "id_objet_microsoft",
                    "nom_utilisateur_principal",
                    "licences_microsoft",
                    "bloquer_informations_identification",
                ),
                "classes": ("collapse",),
            },
        ),
        (
            _("Financement et adhésions"),
            {
                "fields": (
                    "statut_paiement",
                    "parrain_divalt",
                    "premiere_adhesion",
                    "renouvellement_1",
                    "renouvellement_2",
                    "renouvellement_3",
                ),
                "classes": ("collapse",),
            },
        ),
        (
            _("Gestion et qualité des données"),
            {
                "fields": (
                    "completude_profil",
                    "conflits_donnees",
                    "sources_consolidees",
                    "source_creation",
                    "derniere_source_maj",
                ),
                "classes": ("collapse",),
            },
        ),
        (
            _("Audit et métadonnées"),
            {
                "fields": (
                    "date_creation",
                    "date_derniere_mise_a_jour",
                    "cree_par",
                    "modifie_par",
                    "version",
                ),
                "classes": ("collapse",),
            },
        ),
    )

    inlines = [ProfilAdherentHistoriqueInline]

    actions = [
        "calculer_completude",
        "marquer_comme_valide",
        "marquer_comme_rejete",
        "recalculer_completude_selection",
    ]

    def nom_complet_display(self, obj):
        """Affiche le nom complet avec formatage."""
        return format_html(
            "<strong>{}</strong><br><small>{}</small>",
            obj.nom_complet or "Non renseigné",
            obj.prenoms or "",
        )

    nom_complet_display.short_description = _("Nom complet")

    def statut_adherent_display(self, obj):
        """Affiche le statut d'adhérent avec couleur."""
        colors = {
            "prospect": "#ffc107",
            "actif": "#28a745",
            "inactif": "#6c757d",
            "suspendu": "#fd7e14",
            "radie": "#dc3545",
        }
        color = colors.get(obj.statut_adherent, "#6c757d")
        return format_html(
            '<span style="color: {}; font-weight: bold;">{}</span>',
            color,
            obj.get_statut_adherent_display(),
        )

    statut_adherent_display.short_description = _("Statut")

    def statut_paiement_display(self, obj):
        """Affiche le statut de paiement avec couleur."""
        colors = {
            "a_jour": "#28a745",
            "en_retard": "#ffc107",
            "impaye": "#fd7e14",
            "rembourse": "#dc3545",
        }
        color = colors.get(obj.statut_paiement, "#6c757d")
        return format_html(
            '<span style="color: {};">{}</span>',
            color,
            obj.get_statut_paiement_display(),
        )

    statut_paiement_display.short_description = _("Paiement")

    def completude_display(self, obj):
        """Affiche la complétude avec barre de progression."""
        color = (
            "#28a745"
            if obj.completude_profil >= 80
            else "#ffc107" if obj.completude_profil >= 50 else "#dc3545"
        )
        return format_html(
            '<div style="width: 60px; background: #e9ecef; border-radius: 3px;">'
            '<div style="width: {}%; background: {}; height: 20px; border-radius: 3px; text-align: center; line-height: 20px; color: white; font-size: 11px;">'
            "{}%</div></div>",
            obj.completude_profil,
            color,
            obj.completude_profil,
        )

    completude_display.short_description = _("Complétude")

    def statut_validation_display(self, obj):
        """Affiche le statut de validation avec icône."""
        icons = {"en_attente": "⏳", "valide": "✅", "rejete": "❌"}
        return format_html(
            "{} {}",
            icons.get(obj.statut_validation, "❓"),
            obj.get_statut_validation_display(),
        )

    statut_validation_display.short_description = _("Validation")

    def actions_rapides(self, obj):
        """Affiche des actions rapides."""
        actions = []

        if obj.statut_validation == "en_attente":
            actions.append(
                '<a href="#" onclick="alert(\'Validation en cours...\');" style="color: green;">✅ Valider</a>'
            )

        if obj.completude_profil < 80:
            actions.append(
                '<a href="#" onclick="alert(\'Calcul en cours...\');" style="color: blue;">📊 Recalculer</a>'
            )

        return format_html(" | ".join(actions)) if actions else "-"

    actions_rapides.short_description = _("Actions")

    # Actions personnalisées
    def calculer_completude(self, request, queryset):
        """Recalcule la complétude pour les profils sélectionnés."""
        count = 0
        for profil in queryset:
            profil.calculer_completude()
            profil.save()
            count += 1
        self.message_user(request, f"Complétude recalculée pour {count} profil(s).")

    calculer_completude.short_description = _("Recalculer la complétude")

    def marquer_comme_valide(self, request, queryset):
        """Marque les profils comme validés."""
        count = queryset.update(statut_validation="valide")
        self.message_user(request, f"{count} profil(s) marqué(s) comme validé(s).")

    marquer_comme_valide.short_description = _("Marquer comme validé")

    def marquer_comme_rejete(self, request, queryset):
        """Marque les profils comme rejetés."""
        count = queryset.update(statut_validation="rejete")
        self.message_user(request, f"{count} profil(s) marqué(s) comme rejeté(s).")

    marquer_comme_rejete.short_description = _("Marquer comme rejeté")


@admin.register(ProfilAdherentHistorique)
class ProfilAdherentHistoriqueAdmin(admin.ModelAdmin):
    """Administration de l'historique des modifications."""

    list_display = [
        "id",
        "profil_adherent",
        "champ_modifie",
        "type_modification",
        "source_modification",
        "modifie_par",
        "date_modification",
        "valide_display",
    ]

    list_filter = [
        "type_modification",
        "source_modification",
        "modifie_par",
        "automatique",
        "necessite_validation",
        "date_modification",
    ]

    search_fields = [
        "profil_adherent__id_divalt",
        "profil_adherent__prenoms",
        "profil_adherent__noms",
        "champ_modifie",
        "source_modification",
        "modifie_par",
    ]

    ordering = ["-date_modification"]

    readonly_fields = [
        "date_modification",
        "version_avant",
        "version_apres",
        "duree_depuis_modification_display",
    ]

    fieldsets = (
        (
            _("Modification"),
            {
                "fields": (
                    "profil_adherent",
                    "champ_modifie",
                    "type_modification",
                    "ancienne_valeur",
                    "nouvelle_valeur",
                )
            },
        ),
        (
            _("Métadonnées"),
            {
                "fields": (
                    "source_modification",
                    "date_modification",
                    "modifie_par",
                    "raison_modification",
                    "automatique",
                ),
            },
        ),
        (
            _("Versions"),
            {
                "fields": (
                    "version_avant",
                    "version_apres",
                ),
                "classes": ("collapse",),
            },
        ),
        (
            _("Validation"),
            {
                "fields": (
                    "necessite_validation",
                    "valide_par",
                    "date_validation",
                ),
                "classes": ("collapse",),
            },
        ),
        (
            _("Informations supplémentaires"),
            {
                "fields": (
                    "confiance_modification",
                    "metadonnees",
                ),
                "classes": ("collapse",),
            },
        ),
    )

    def valide_display(self, obj):
        """Affiche le statut de validation."""
        if obj.est_valide:
            return format_html('<span style="color: green;">✅ Validé</span>')
        elif obj.necessite_validation:
            return format_html('<span style="color: orange;">⏳ En attente</span>')
        return format_html('<span style="color: gray;">➖ N/A</span>')

    valide_display.short_description = _("Validé")

    def duree_depuis_modification_display(self, obj):
        """Affiche la durée depuis la modification."""
        duree = obj.duree_depuis_modification
        if duree.days > 0:
            return f"{duree.days} jour(s)"
        elif duree.seconds > 3600:
            return f"{duree.seconds // 3600} heure(s)"
        else:
            return f"{duree.seconds // 60} minute(s)"

    duree_depuis_modification_display.short_description = _("Il y a")
