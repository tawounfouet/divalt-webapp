from django.db import models
from django.utils import timezone
from django.utils.translation import gettext_lazy as _


class TresorerieJournal(models.Model):
    """
    Modèle pour le journal de trésorerie et suivi des adhésions.
    Table de transit pour le suivi financier et administratif des adhérents.
    """

    # Informations personnelles de base
    nom = models.CharField(
        _("Nom"),
        max_length=255,
        db_index=True,
        help_text=_("Nom de famille de l'adhérent"),
    )

    prenom = models.CharField(
        _("Prénom"), max_length=255, blank=True, help_text=_("Prénom de l'adhérent")
    )

    # Statut et commentaires
    STATUT_CHOICES = [
        ("AC", _("Actif")),
        ("IN", _("Inactif")),
        ("DE", _("Démission")),
        ("SU", _("Suspendu")),
        ("AT", _("En attente")),
        ("NV", _("Nouveau")),
    ]

    statut = models.CharField(
        _("Statut"),
        max_length=2,
        choices=STATUT_CHOICES,
        blank=True,
        db_index=True,
        help_text=_("Statut de l'adhérent (AC=Actif, IN=Inactif, DE=Démission)"),
    )

    commentaires = models.TextField(
        _("Commentaires"),
        blank=True,
        default="",
        help_text=_("Commentaires et notes sur l'adhérent"),
    )

    # Dates importantes
    annee_premiere_adhesion = models.PositiveIntegerField(
        _("Année 1ère adhésion"),
        null=True,
        blank=True,
        db_index=True,
        help_text=_("Année de la première adhésion à l'association"),
    )

    annee_demission = models.PositiveIntegerField(
        _("Année démission"),
        null=True,
        blank=True,
        help_text=_("Année de démission de l'association"),
    )

    # Coordonnées
    telephone = models.CharField(
        _("Téléphone"), max_length=50, blank=True, help_text=_("Numéro de téléphone")
    )

    email = models.EmailField(
        _("Email"),
        max_length=255,
        blank=True,
        default="",
        db_index=True,
        help_text=_("Adresse email personnelle"),
    )

    # Identifiants Microsoft (réconciliation avec Microsoft Import)
    id_objet_microsoft = models.CharField(
        _("ID de l'objet Microsoft"),
        max_length=255,
        blank=True,
        db_index=True,
        help_text=_("Object ID Microsoft Entra ID pour réconciliation"),
    )

    nom_microsoft = models.CharField(
        _("Nom Microsoft"),
        max_length=255,
        blank=True,
        help_text=_("Nom tel qu'enregistré dans Microsoft"),
    )

    prenom_microsoft = models.CharField(
        _("Prénom Microsoft"),
        max_length=255,
        blank=True,
        help_text=_("Prénom tel qu'enregistré dans Microsoft"),
    )

    email_divalt = models.EmailField(
        _("Email Divalt"),
        max_length=255,
        blank=True,
        unique=True,
        db_index=True,
        help_text=_(
            "Adresse email @diversitealternative.org - Clé de réconciliation principale"
        ),
    )

    # Identifiants internes Divalt
    id_divalt = models.CharField(
        _("ID Divalt"),
        max_length=100,
        blank=True,
        unique=True,
        db_index=True,
        help_text=_("Identifiant unique Divalt"),
    )

    # Identifiants composés (champs calculés ou générés)
    id_annee = models.CharField(
        _("ID Année"),
        max_length=50,
        blank=True,
        db_index=True,
        help_text=_("Identifiant basé sur l'année (#1 ID_année)"),
    )

    id_rang = models.CharField(
        _("ID Rang"),
        max_length=50,
        blank=True,
        help_text=_("Identifiant de rang (#ID_rang)"),
    )

    id_rang2 = models.CharField(
        _("ID Rang 2"),
        max_length=50,
        blank=True,
        help_text=_("Identifiant de rang secondaire (#ID_rang2)"),
    )

    id_trigram = models.CharField(
        _("ID Trigram"),
        max_length=10,
        blank=True,
        db_index=True,
        help_text=_("Identifiant trigramme (#2 ID_Trigram)"),
    )

    # Métadonnées d'importation
    date_importation = models.DateTimeField(
        _("Date d'importation"), default=timezone.now, db_index=True
    )

    fichier_source = models.CharField(
        _("Fichier source"),
        max_length=255,
        blank=True,
        help_text=_("Nom du fichier Excel/CSV source"),
    )

    ligne_source = models.PositiveIntegerField(
        _("Ligne source"),
        null=True,
        blank=True,
        help_text=_("Numéro de ligne dans le fichier source"),
    )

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
        help_text=_("Statut du traitement dans le pipeline de données"),
    )

    notes_erreur = models.TextField(_("Notes d'erreur"), blank=True)

    class Meta:
        verbose_name = _("Journal de trésorerie")
        verbose_name_plural = _("Journal de trésorerie")
        db_table = "tresorerie_journal"
        ordering = ["-date_importation", "nom", "prenom"]
        indexes = [
            models.Index(fields=["nom", "prenom"], name="idx_treso_nom_prenom"),
            models.Index(fields=["email"], name="idx_treso_email"),
            models.Index(fields=["email_divalt"], name="idx_treso_email_divalt"),
            models.Index(fields=["id_objet_microsoft"], name="idx_treso_ms_id"),
            models.Index(fields=["id_divalt"], name="idx_treso_id_divalt"),
            models.Index(fields=["statut"], name="idx_treso_statut"),
            models.Index(fields=["annee_premiere_adhesion"], name="idx_treso_annee"),
            models.Index(fields=["date_importation"], name="idx_treso_import"),
            models.Index(fields=["statut_traitement"], name="idx_treso_trait"),
        ]

    def __str__(self):
        email = self.email_divalt or self.email or "Sans email"
        return f"Tréso - {self.nom} {self.prenom} ({email})"

    @property
    def est_traite(self):
        """Retourne True si l'import a été traité avec succès."""
        return self.statut_traitement == "traite"

    @property
    def a_erreur(self):
        """Retourne True si le traitement a généré une erreur."""
        return self.statut_traitement == "erreur"

    @property
    def est_actif(self):
        """Retourne True si l'adhérent est actuellement actif."""
        return self.statut == "AC"

    @property
    def a_demissionne(self):
        """Retourne True si l'adhérent a démissionné."""
        return self.statut == "DE" and self.annee_demission is not None

    @property
    def nom_complet(self):
        """Retourne le nom complet de l'adhérent."""
        if self.prenom:
            return f"{self.prenom} {self.nom}"
        return self.nom

    @property
    def anciennete_annees(self):
        """Retourne le nombre d'années depuis la première adhésion."""
        if not self.annee_premiere_adhesion:
            return None
        from datetime import datetime

        annee_actuelle = datetime.now().year
        return annee_actuelle - self.annee_premiere_adhesion

    @property
    def est_dans_microsoft(self):
        """Retourne True si l'adhérent a un compte Microsoft."""
        return bool(self.id_objet_microsoft and self.email_divalt)

    def generer_id_trigram(self):
        """
        Génère un trigramme basé sur le prénom et nom.
        Format: {1ère lettre prénom}{2 premières lettres nom en majuscules}
        Exemple: Cindy ATIOZANG -> CAT
        """
        if not self.nom:
            return ""

        # Prendre la 1ère lettre du prénom (ou X si pas de prénom)
        prenom_part = self.prenom[0].upper() if self.prenom else "X"

        # Prendre les 2 premières lettres du premier mot du nom
        # (gérer les noms composés en prenant le premier mot)
        premier_nom = self.nom.split()[0] if self.nom else ""
        nom_part = (
            premier_nom[:2].upper() if len(premier_nom) >= 2 else premier_nom.upper()
        )

        return f"{prenom_part}{nom_part}"

    def generer_id_annee(self):
        """
        Génère l'ID basé sur l'année de première adhésion.
        Format: {année sur 2 chiffres}
        Exemple: 2016 -> 16
        """
        if not self.annee_premiere_adhesion:
            return ""
        # Garder les 2 derniers chiffres de l'année
        return str(self.annee_premiere_adhesion)[-2:]

    def generer_id_divalt(self):
        """
        Génère l'ID Divalt complet.
        Format: DA{année}-{rang:003}-{trigram}
        Exemple: DA16-002-CAT
        """
        if not all([self.annee_premiere_adhesion, self.id_rang, self.id_trigram]):
            return ""

        annee = str(self.annee_premiere_adhesion)[-2:]  # 2 derniers chiffres
        rang = self.id_rang.zfill(3)  # Padding avec des zéros (002)
        trigram = self.id_trigram.upper()

        return f"DA{annee}-{rang}-{trigram}"

    def save(self, *args, **kwargs):
        """Override save pour générer automatiquement certains IDs si nécessaire."""
        # Générer le trigramme si absent
        if not self.id_trigram:
            self.id_trigram = self.generer_id_trigram()

        # Générer l'ID année si absent
        if not self.id_annee and self.annee_premiere_adhesion:
            self.id_annee = self.generer_id_annee()

        super().save(*args, **kwargs)
