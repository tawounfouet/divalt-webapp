from django.db import models
from django.utils import timezone
from django.utils.translation import gettext_lazy as _
from django.core.validators import RegexValidator, MinValueValidator, MaxValueValidator
import uuid


class ProfilAdherent(models.Model):
    """
    Modèle principal pour les profils d'adhérents consolidés.
    Représente la vue unifiée des données membres après traitement et réconciliation.
    """

    # Identifiant unique Divalt
    id_divalt = models.CharField(
        _("ID Divalt"),
        max_length=20,
        primary_key=True,
        unique=True,
        help_text=_("Format DA-AAAA-XXX"),
    )

    # Statut d'adhésion
    STATUT_ADHERENT_CHOICES = [
        ("prospect", _("Prospect")),
        ("actif", _("Actif")),
        ("inactif", _("Inactif")),
        ("suspendu", _("Suspendu")),
        ("radie", _("Radié")),
    ]

    statut_adherent = models.CharField(
        _("Statut d'adhérent"),
        max_length=20,
        choices=STATUT_ADHERENT_CHOICES,
        default="prospect",
        db_index=True,
    )

    # Dates importantes
    date_adhesion = models.DateField(
        _("Date d'adhésion"), null=True, blank=True, db_index=True
    )

    date_sortie = models.DateField(
        _("Date de sortie"),
        null=True,
        blank=True,
        help_text=_("Date de fin d'adhésion ou de radiation"),
    )

    # Informations personnelles
    prenoms = models.CharField(_("Prénoms"), max_length=100, blank=True)

    noms = models.CharField(_("Noms"), max_length=100, blank=True, db_index=True)

    date_naissance = models.DateField(_("Date de naissance"), null=True, blank=True)

    # Nationalités et origine
    pays_origine = models.CharField(_("Pays d'origine"), max_length=100, blank=True)

    nationalite_1 = models.CharField(_("Nationalité 1"), max_length=100, blank=True)

    nationalite_2 = models.CharField(_("Nationalité 2"), max_length=100, blank=True)

    nationalite_3 = models.CharField(_("Nationalité 3"), max_length=100, blank=True)

    pays_residence = models.CharField(
        _("Pays de résidence"), max_length=100, blank=True
    )

    # Parrainage
    parrain_divalt = models.CharField(
        _("Parrain Divalt"),
        max_length=100,
        blank=True,
        help_text=_("ID ou nom du parrain au sein de Divalt"),
    )

    # Informations professionnelles
    statut_professionnel = models.CharField(
        _("Statut professionnel"), max_length=100, blank=True
    )

    secteur_activite = models.CharField(
        _("Secteur d'activité"), max_length=100, blank=True
    )

    entreprise = models.CharField(_("Entreprise"), max_length=255, blank=True)

    poste_occupe = models.CharField(_("Poste occupé"), max_length=255, blank=True)

    domaine_etude_professionnel = models.TextField(
        _("Domaine d'étude professionnel"), blank=True
    )

    ecoles = models.TextField(_("Écoles"), blank=True)

    diplomes = models.TextField(_("Diplômes"), blank=True)

    # Contact principal (clé de réconciliation)
    adresse_mail_personnelle = models.EmailField(
        _("Adresse mail personnelle"),
        unique=True,
        db_index=True,
        help_text=_("Clé de réconciliation principale"),
    )

    adresse_postale = models.TextField(_("Adresse postale"), blank=True)

    # Téléphones
    phone_regex = RegexValidator(
        regex=r"^\+?1?\d{9,15}$",
        message=_(
            "Le numéro de téléphone doit être au format: '+999999999'. Jusqu'à 15 chiffres autorisés."
        ),
    )

    numero_telephone_principal = models.CharField(
        _("Numéro de téléphone principal"),
        validators=[phone_regex],
        max_length=17,
        blank=True,
    )

    numero_telephone_whatsapp = models.CharField(
        _("Numéro WhatsApp"), validators=[phone_regex], max_length=17, blank=True
    )

    autre_numero_telephone = models.CharField(
        _("Autre numéro de téléphone"),
        validators=[phone_regex],
        max_length=17,
        blank=True,
    )

    # Réseaux sociaux
    compte_linkedin = models.URLField(_("Compte LinkedIn"), max_length=255, blank=True)

    compte_facebook = models.CharField(_("Compte Facebook"), max_length=100, blank=True)

    compte_instagram = models.CharField(
        _("Compte Instagram"), max_length=100, blank=True
    )

    compte_twitter = models.CharField(_("Compte Twitter"), max_length=100, blank=True)

    # Informations Microsoft 365
    id_objet_microsoft = models.CharField(
        _("ID Objet Microsoft"),
        max_length=255,
        blank=True,
        unique=True,
        null=True,
        help_text=_("Object ID Microsoft Entra ID"),
    )

    bloquer_informations_identification = models.BooleanField(
        _("Bloquer informations d'identification"), default=False
    )

    nom_utilisateur_principal = models.CharField(
        _("Nom d'utilisateur principal (UPN)"),
        max_length=255,
        blank=True,
        help_text=_("UPN Microsoft"),
    )

    licences_microsoft = models.TextField(
        _("Licences Microsoft"), blank=True, help_text=_("Licences Microsoft assignées")
    )

    # Statut financier
    STATUT_PAIEMENT_CHOICES = [
        ("a_jour", _("À jour")),
        ("en_retard", _("En retard")),
        ("impaye", _("Impayé")),
        ("rembourse", _("Remboursé")),
    ]

    statut_paiement = models.CharField(
        _("Statut de paiement"),
        max_length=20,
        choices=STATUT_PAIEMENT_CHOICES,
        default="a_jour",
        db_index=True,
    )

    # Historique des adhésions (stockage JSON)
    premiere_adhesion = models.JSONField(
        _("Première adhésion"),
        default=dict,
        blank=True,
        help_text=_("Données de la première adhésion"),
    )

    renouvellement_1 = models.JSONField(_("Renouvellement 1"), default=dict, blank=True)

    renouvellement_2 = models.JSONField(_("Renouvellement 2"), default=dict, blank=True)

    renouvellement_3 = models.JSONField(_("Renouvellement 3"), default=dict, blank=True)

    renouvellement_4 = models.JSONField(_("Renouvellement 4"), default=dict, blank=True)

    renouvellement_5 = models.JSONField(_("Renouvellement 5"), default=dict, blank=True)

    renouvellement_6 = models.JSONField(_("Renouvellement 6"), default=dict, blank=True)

    renouvellement_7 = models.JSONField(_("Renouvellement 7"), default=dict, blank=True)

    # Métadonnées de gestion
    date_creation = models.DateTimeField(
        _("Date de création"), default=timezone.now, db_index=True
    )

    date_derniere_mise_a_jour = models.DateTimeField(
        _("Date de dernière mise à jour"), auto_now=True, db_index=True
    )

    source_creation = models.CharField(
        _("Source de création"),
        max_length=100,
        blank=True,
        help_text=_("Source qui a créé ce profil"),
    )

    # Sources consolidées (tableau de texte pour PostgreSQL, TextField pour SQLite)
    sources_consolidees = models.TextField(
        _("Sources consolidées"),
        blank=True,
        help_text=_(
            "Liste des sources de données consolidées (séparées par des virgules)"
        ),
    )

    derniere_source_maj = models.CharField(
        _("Dernière source de MAJ"), max_length=100, blank=True
    )

    # Qualité des données
    completude_profil = models.PositiveIntegerField(
        _("Complétude du profil"),
        default=0,
        validators=[MinValueValidator(0), MaxValueValidator(100)],
        help_text=_("Pourcentage de complétude (0-100%)"),
    )

    conflits_donnees = models.TextField(
        _("Conflits de données"),
        blank=True,
        help_text=_("Description des conflits détectés entre les sources"),
    )

    # Validation
    STATUT_VALIDATION_CHOICES = [
        ("en_attente", _("En attente")),
        ("valide", _("Validé")),
        ("rejete", _("Rejeté")),
    ]

    statut_validation = models.CharField(
        _("Statut de validation"),
        max_length=20,
        choices=STATUT_VALIDATION_CHOICES,
        default="en_attente",
        db_index=True,
    )

    notes_validation = models.TextField(_("Notes de validation"), blank=True)

    # Audit
    cree_par = models.CharField(_("Créé par"), max_length=100, blank=True)

    modifie_par = models.CharField(_("Modifié par"), max_length=100, blank=True)

    version = models.PositiveIntegerField(
        _("Version"),
        default=1,
        help_text=_("Numéro de version pour le contrôle des modifications"),
    )

    class Meta:
        verbose_name = _("Profil Adhérent")
        verbose_name_plural = _("Profils Adhérents")
        db_table = "profil_adherent"
        ordering = ["-date_creation"]
        indexes = [
            models.Index(fields=["statut_adherent"], name="idx_profil_statut"),
            models.Index(fields=["date_adhesion"], name="idx_profil_date_adhesion"),
            models.Index(fields=["adresse_mail_personnelle"], name="idx_profil_email"),
            models.Index(fields=["statut_paiement"], name="idx_profil_paiement"),
            models.Index(fields=["statut_validation"], name="idx_profil_validation"),
            models.Index(fields=["date_creation"], name="idx_profil_creation"),
            models.Index(fields=["date_derniere_mise_a_jour"], name="idx_profil_maj"),
        ]

    def __str__(self):
        return f"{self.id_divalt} - {self.prenoms} {self.noms}"

    def save(self, *args, **kwargs):
        """Override save pour générer l'ID Divalt et incrémenter la version."""
        if not self.id_divalt:
            self.id_divalt = self.generer_id_divalt()

        # Incrémenter la version si ce n'est pas une création
        if self.pk and not kwargs.get("force_insert", False):
            self.version += 1

        super().save(*args, **kwargs)

    @classmethod
    def generer_id_divalt(cls):
        """Génère un ID Divalt unique au format DA-AAAA-XXX."""
        annee_courante = timezone.now().year

        # Compter les profils créés cette année
        count = cls.objects.filter(
            id_divalt__startswith=f"DA-{annee_courante}-"
        ).count()

        # Générer le nouvel ID
        nouveau_numero = count + 1
        return f"DA-{annee_courante}-{nouveau_numero:03d}"

    @property
    def nom_complet(self):
        """Retourne le nom complet."""
        return f"{self.prenoms} {self.noms}".strip()

    @property
    def age(self):
        """Calcule l'âge à partir de la date de naissance."""
        if not self.date_naissance:
            return None
        today = timezone.now().date()
        return (
            today.year
            - self.date_naissance.year
            - (
                (today.month, today.day)
                < (self.date_naissance.month, self.date_naissance.day)
            )
        )

    @property
    def est_actif(self):
        """Vérifie si l'adhérent est actif."""
        return self.statut_adherent == "actif"

    @property
    def a_compte_microsoft(self):
        """Vérifie si l'adhérent a un compte Microsoft."""
        return bool(self.id_objet_microsoft or self.nom_utilisateur_principal)

    def get_sources_consolidees_list(self):
        """Retourne la liste des sources consolidées."""
        if not self.sources_consolidees:
            return []
        return [
            source.strip()
            for source in self.sources_consolidees.split(",")
            if source.strip()
        ]

    def ajouter_source_consolidee(self, source):
        """Ajoute une source à la liste des sources consolidées."""
        sources = self.get_sources_consolidees_list()
        if source not in sources:
            sources.append(source)
            self.sources_consolidees = ", ".join(sources)

    def calculer_completude(self):
        """Calcule le pourcentage de complétude du profil."""
        champs_obligatoires = [
            "prenoms",
            "noms",
            "adresse_mail_personnelle",
            "date_naissance",
            "pays_residence",
            "numero_telephone_principal",
            "statut_professionnel",
        ]

        champs_optionnels = [
            "pays_origine",
            "nationalite_1",
            "secteur_activite",
            "entreprise",
            "poste_occupe",
            "adresse_postale",
            "compte_linkedin",
        ]

        # Les champs obligatoires comptent double
        total_possible = len(champs_obligatoires) * 2 + len(champs_optionnels)
        champs_obligatoires_remplis = sum(
            2
            for champ in champs_obligatoires
            if getattr(self, champ, None) and str(getattr(self, champ)).strip()
        )
        champs_optionnels_remplis = sum(
            1
            for champ in champs_optionnels
            if getattr(self, champ, None) and str(getattr(self, champ)).strip()
        )

        score = champs_obligatoires_remplis + champs_optionnels_remplis
        self.completude_profil = int((score / total_possible) * 100)
        return self.completude_profil
