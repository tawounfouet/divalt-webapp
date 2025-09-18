from django.db import models
from django.utils import timezone
from django.utils.translation import gettext_lazy as _
from .profil_adherent import ProfilAdherent


class ProfilAdherentHistorique(models.Model):
    """
    Modèle pour l'historique des modifications des profils d'adhérents.
    Permet de tracer toutes les modifications apportées aux profils.
    """

    # Relation avec le profil adhérent
    profil_adherent = models.ForeignKey(
        ProfilAdherent,
        on_delete=models.CASCADE,
        related_name="historique",
        verbose_name=_("Profil adhérent"),
        help_text=_("Profil adhérent concerné par la modification"),
    )

    # Détails de la modification
    champ_modifie = models.CharField(
        _("Champ modifié"),
        max_length=100,
        db_index=True,
        help_text=_("Nom du champ qui a été modifié"),
    )

    ancienne_valeur = models.TextField(
        _("Ancienne valeur"),
        blank=True,
        null=True,
        help_text=_("Valeur avant modification"),
    )

    nouvelle_valeur = models.TextField(
        _("Nouvelle valeur"),
        blank=True,
        null=True,
        help_text=_("Valeur après modification"),
    )

    # Métadonnées de la modification
    source_modification = models.CharField(
        _("Source de modification"),
        max_length=100,
        blank=True,
        help_text=_("Source ou système ayant effectué la modification"),
    )

    date_modification = models.DateTimeField(
        _("Date de modification"), default=timezone.now, db_index=True
    )

    modifie_par = models.CharField(
        _("Modifié par"),
        max_length=100,
        blank=True,
        help_text=_("Utilisateur ou système ayant effectué la modification"),
    )

    raison_modification = models.TextField(
        _("Raison de la modification"),
        blank=True,
        help_text=_("Explication ou justification de la modification"),
    )

    # Types de modification
    TYPE_MODIFICATION_CHOICES = [
        ("creation", _("Création")),
        ("mise_a_jour", _("Mise à jour")),
        ("correction", _("Correction")),
        ("consolidation", _("Consolidation")),
        ("validation", _("Validation")),
        ("suppression", _("Suppression")),
        ("restauration", _("Restauration")),
    ]

    type_modification = models.CharField(
        _("Type de modification"),
        max_length=20,
        choices=TYPE_MODIFICATION_CHOICES,
        default="mise_a_jour",
        db_index=True,
    )

    # Informations additionnelles
    version_avant = models.PositiveIntegerField(
        _("Version avant"),
        null=True,
        blank=True,
        help_text=_("Numéro de version avant la modification"),
    )

    version_apres = models.PositiveIntegerField(
        _("Version après"),
        null=True,
        blank=True,
        help_text=_("Numéro de version après la modification"),
    )

    # Métadonnées JSON pour des informations complexes
    metadonnees = models.JSONField(
        _("Métadonnées"),
        default=dict,
        blank=True,
        help_text=_("Informations additionnelles sur la modification"),
    )

    # Validation et approbation
    necessite_validation = models.BooleanField(
        _("Nécessite validation"),
        default=False,
        help_text=_("Indique si cette modification nécessite une validation"),
    )

    valide_par = models.CharField(
        _("Validé par"),
        max_length=100,
        blank=True,
        help_text=_("Personne ayant validé la modification"),
    )

    date_validation = models.DateTimeField(
        _("Date de validation"), null=True, blank=True
    )

    # Indicateurs de qualité
    confiance_modification = models.PositiveIntegerField(
        _("Confiance modification"),
        default=100,
        help_text=_("Niveau de confiance dans la modification (0-100%)"),
    )

    automatique = models.BooleanField(
        _("Modification automatique"),
        default=False,
        help_text=_("Indique si la modification a été effectuée automatiquement"),
    )

    class Meta:
        verbose_name = _("Historique Profil Adhérent")
        verbose_name_plural = _("Historiques Profils Adhérents")
        db_table = "profil_adherent_historique"
        ordering = ["-date_modification"]
        indexes = [
            models.Index(
                fields=["profil_adherent", "date_modification"],
                name="idx_hist_profil_date",
            ),
            models.Index(fields=["champ_modifie"], name="idx_hist_champ"),
            models.Index(fields=["source_modification"], name="idx_hist_source"),
            models.Index(fields=["modifie_par"], name="idx_hist_modifie_par"),
            models.Index(fields=["type_modification"], name="idx_hist_type"),
            models.Index(fields=["date_modification"], name="idx_hist_date"),
            models.Index(fields=["necessite_validation"], name="idx_hist_validation"),
        ]

        # Contraintes
        constraints = [
            models.CheckConstraint(
                check=models.Q(confiance_modification__gte=0)
                & models.Q(confiance_modification__lte=100),
                name="check_confiance_modification_range",
            ),
        ]

    def __str__(self):
        return f"{self.profil_adherent.id_divalt} - {self.champ_modifie} ({self.date_modification.strftime('%Y-%m-%d %H:%M')})"

    @property
    def id_divalt(self):
        """Raccourci pour accéder à l'ID Divalt du profil."""
        return self.profil_adherent.id_divalt

    @property
    def a_change_valeur(self):
        """Vérifie si la valeur a réellement changé."""
        return self.ancienne_valeur != self.nouvelle_valeur

    @property
    def est_valide(self):
        """Vérifie si la modification a été validée."""
        return bool(self.valide_par and self.date_validation)

    @property
    def duree_depuis_modification(self):
        """Calcule le temps écoulé depuis la modification."""
        return timezone.now() - self.date_modification

    def marquer_comme_valide(self, validateur, raison=None):
        """Marque la modification comme validée."""
        self.valide_par = validateur
        self.date_validation = timezone.now()
        if raison:
            if not self.metadonnees:
                self.metadonnees = {}
            self.metadonnees["raison_validation"] = raison
        self.save()

    @classmethod
    def creer_entree_historique(
        cls,
        profil,
        champ,
        ancienne_valeur,
        nouvelle_valeur,
        source=None,
        modifie_par=None,
        raison=None,
        type_modif="mise_a_jour",
    ):
        """
        Méthode utilitaire pour créer une entrée d'historique.

        Args:
            profil: Instance de ProfilAdherent
            champ: Nom du champ modifié
            ancienne_valeur: Valeur avant modification
            nouvelle_valeur: Valeur après modification
            source: Source de la modification
            modifie_par: Utilisateur ayant effectué la modification
            raison: Raison de la modification
            type_modif: Type de modification
        """
        return cls.objects.create(
            profil_adherent=profil,
            champ_modifie=champ,
            ancienne_valeur=(
                str(ancienne_valeur) if ancienne_valeur is not None else None
            ),
            nouvelle_valeur=(
                str(nouvelle_valeur) if nouvelle_valeur is not None else None
            ),
            source_modification=source or "manuel",
            modifie_par=modifie_par or "système",
            raison_modification=raison or "",
            type_modification=type_modif,
            version_avant=profil.version,
            version_apres=profil.version + 1,
        )

    @classmethod
    def obtenir_historique_champ(cls, profil, champ, limite=10):
        """
        Obtient l'historique d'un champ spécifique pour un profil.

        Args:
            profil: Instance de ProfilAdherent
            champ: Nom du champ
            limite: Nombre maximum d'entrées à retourner
        """
        return cls.objects.filter(profil_adherent=profil, champ_modifie=champ).order_by(
            "-date_modification"
        )[:limite]

    @classmethod
    def obtenir_modifications_recentes(cls, jours=7, limite=50):
        """
        Obtient les modifications récentes.

        Args:
            jours: Nombre de jours à considérer
            limite: Nombre maximum d'entrées à retourner
        """
        date_limite = timezone.now() - timezone.timedelta(days=jours)
        return cls.objects.filter(date_modification__gte=date_limite).order_by(
            "-date_modification"
        )[:limite]

    @classmethod
    def obtenir_modifications_par_source(cls, source, limite=50):
        """
        Obtient les modifications par source.

        Args:
            source: Source des modifications
            limite: Nombre maximum d'entrées à retourner
        """
        return cls.objects.filter(source_modification=source).order_by(
            "-date_modification"
        )[:limite]
