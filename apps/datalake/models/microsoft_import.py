from django.db import models
from django.utils import timezone
from django.utils.translation import gettext_lazy as _


class MicrosoftImport(models.Model):
    """
    Modèle pour l'importation des données Microsoft 365/Entra ID.
    Table de transit basée sur le cahier des charges Divalt.
    """

    # Identifiants et informations de base
    nom_complet = models.CharField(
        _("Nom complet"), max_length=255, blank=True, db_index=True
    )

    dir_sync_enabled = models.BooleanField(
        _("Directory Sync activé"),
        default=False,
        help_text=_("Indique si la synchronisation d'annuaire est activée"),
    )

    nom_utilisateur_principal = models.CharField(
        _("Nom d'utilisateur principal (UPN)"),
        max_length=255,
        db_index=True,
        help_text=_("UPN - Clé de réconciliation principale"),
    )

    id_objet = models.CharField(
        _("ID Objet"),
        max_length=255,
        unique=True,
        db_index=True,
        help_text=_("Object ID Microsoft Entra ID"),
    )

    prenom = models.CharField(_("Prénom"), max_length=255, blank=True)

    nom = models.CharField(_("Nom"), max_length=255, blank=True)

    # Informations temporelles
    date_creation = models.DateTimeField(_("Date de création"), null=True, blank=True)

    horodatage_suppression_reversible = models.DateTimeField(
        _("Horodatage suppression réversible"),
        null=True,
        blank=True,
        help_text=_("Date de suppression réversible du compte"),
    )

    heure_derniere_synchronisation_annuaire = models.DateTimeField(
        _("Heure dernière synchronisation annuaire"), null=True, blank=True
    )

    horodatage_dernier_changement_mot_passe = models.DateTimeField(
        _("Horodatage dernier changement mot de passe"), null=True, blank=True
    )

    # Informations organisationnelles
    titre = models.CharField(
        _("Titre"), max_length=255, blank=True, help_text=_("Titre du poste")
    )

    service = models.CharField(
        _("Service"), max_length=255, blank=True, help_text=_("Département ou service")
    )

    position_defaut_donnees = models.CharField(
        _("Position défaut données"), max_length=255, blank=True
    )

    lieu_utilisation = models.CharField(
        _("Lieu d'utilisation"), max_length=255, blank=True
    )

    # Informations géographiques
    ville = models.CharField(_("Ville"), max_length=100, blank=True)

    country_or_region = models.CharField(
        _("Pays ou région"), max_length=100, blank=True
    )

    bureau = models.CharField(_("Bureau"), max_length=255, blank=True)

    state_or_province = models.CharField(
        _("État ou province"), max_length=100, blank=True
    )

    code_postal = models.CharField(_("Code postal"), max_length=20, blank=True)

    adresse_postale = models.TextField(_("Adresse postale"), blank=True)

    # Informations de contact
    telephone_mobile = models.CharField(
        _("Téléphone mobile"), max_length=50, blank=True
    )

    numero_telephone = models.CharField(
        _("Numéro de téléphone"), max_length=50, blank=True
    )

    telecopie = models.CharField(_("Télécopie"), max_length=50, blank=True)

    adresses_proxy = models.TextField(
        _("Adresses proxy"),
        blank=True,
        help_text=_("Peut contenir plusieurs adresses séparées"),
    )

    # Paramètres de sécurité et compte
    bloquer_informations_identification = models.BooleanField(
        _("Bloquer informations d'identification"), default=False
    )

    mot_passe_expire_jamais = models.BooleanField(
        _("Mot de passe n'expire jamais"), default=False
    )

    # Licences et paramètres
    licences = models.TextField(
        _("Licences"), blank=True, help_text=_("Peut contenir plusieurs licences")
    )

    langue_par_defaut = models.CharField(
        _("Langue par défaut"),
        max_length=10,
        blank=True,
        help_text=_("Code langue (ex: fr-FR, en-US)"),
    )

    # Métadonnées d'importation
    date_importation = models.DateTimeField(
        _("Date d'importation"), default=timezone.now, db_index=True
    )

    fichier_source = models.CharField(_("Fichier source"), max_length=255, blank=True)

    ligne_source = models.PositiveIntegerField(_("Ligne source"), null=True, blank=True)

    STATUT_TRAITEMENT_CHOICES = [
        ("en_attente", _("En attente")),
        ("traite", _("Traité")),
        ("erreur", _("Erreur")),
    ]

    statut_traitement = models.CharField(
        _("Statut de traitement"),
        max_length=50,
        choices=STATUT_TRAITEMENT_CHOICES,
        default="en_attente",
        db_index=True,
    )

    notes_erreur = models.TextField(_("Notes d'erreur"), blank=True)

    class Meta:
        verbose_name = _("Import Microsoft")
        verbose_name_plural = _("Imports Microsoft")
        db_table = "microsoft_import"
        ordering = ["-date_importation"]
        indexes = [
            models.Index(fields=["nom_utilisateur_principal"], name="idx_ms_upn"),
            models.Index(fields=["id_objet"], name="idx_ms_object_id"),
            models.Index(fields=["nom_complet"], name="idx_ms_nom_complet"),
            models.Index(fields=["date_importation"], name="idx_ms_date"),
            models.Index(fields=["statut_traitement"], name="idx_ms_statut"),
        ]

    def __str__(self):
        return f"Microsoft - {self.nom_utilisateur_principal} ({self.date_importation.strftime('%Y-%m-%d')})"

    @property
    def est_traite(self):
        """Retourne True si l'import a été traité avec succès."""
        return self.statut_traitement == "traite"

    @property
    def a_erreur(self):
        """Retourne True si le traitement a généré une erreur."""
        return self.statut_traitement == "erreur"

    @property
    def compte_actif(self):
        """Retourne True si le compte est actif (pas de suppression réversible)."""
        return self.horodatage_suppression_reversible is None

    @property
    def a_licences(self):
        """Retourne True si l'utilisateur a des licences assignées."""
        return bool(self.licences and self.licences.strip())

    def get_licences_list(self):
        """Retourne la liste des licences sous forme de liste Python."""
        if not self.licences:
            return []
        # Supposons que les licences sont séparées par des virgules ou des point-virgules
        separators = [",", ";", "\n"]
        licences_list = [self.licences]

        for sep in separators:
            new_list = []
            for licence in licences_list:
                new_list.extend([l.strip() for l in licence.split(sep) if l.strip()])
            licences_list = new_list

        return licences_list

    def get_adresses_proxy_list(self):
        """Retourne la liste des adresses proxy sous forme de liste Python."""
        if not self.adresses_proxy:
            return []
        # Supposons que les adresses sont séparées par des virgules ou des point-virgules
        separators = [",", ";", "\n"]
        adresses_list = [self.adresses_proxy]

        for sep in separators:
            new_list = []
            for adresse in adresses_list:
                new_list.extend([a.strip() for a in adresse.split(sep) if a.strip()])
            adresses_list = new_list

        return adresses_list
