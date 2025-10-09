from django.db import models
from django.utils import timezone
from django.utils.translation import gettext_lazy as _


class HelloAssoPayment(models.Model):
    """
    Modèle pour l'importation des données de paiement HelloAsso (export CSV).
    Table de transit pour les transactions HelloAsso.
    """

    # Identifiants de transaction
    reference_commande = models.CharField(
        _("Référence commande"),
        max_length=50,
        db_index=True,
        help_text=_("Numéro de commande HelloAsso"),
    )

    reference_paiement = models.CharField(
        _("Référence paiement"),
        max_length=50,
        unique=True,
        db_index=True,
        help_text=_("ID unique du paiement - Clé de réconciliation"),
    )

    # Montants
    montant_total = models.DecimalField(
        _("Montant total"),
        max_digits=10,
        decimal_places=2,
        help_text=_("Montant total de la transaction en euros"),
    )

    montant_tarif = models.DecimalField(
        _("Montant du tarif"),
        max_digits=10,
        decimal_places=2,
        null=True,
        blank=True,
        help_text=_("Montant de base du tarif"),
    )

    montant_options = models.DecimalField(
        _("Montant des options"),
        max_digits=10,
        decimal_places=2,
        null=True,
        blank=True,
        help_text=_("Montant des options supplémentaires"),
    )

    don_supplementaire = models.DecimalField(
        _("Don supplémentaire"),
        max_digits=10,
        decimal_places=2,
        null=True,
        blank=True,
        help_text=_("Montant du don supplémentaire"),
    )

    # Code promo
    code_promo = models.CharField(
        _("Code promo"),
        max_length=50,
        blank=True,
        help_text=_("Code promotionnel utilisé"),
    )

    montant_code_promo = models.DecimalField(
        _("Montant du code promo"),
        max_digits=10,
        decimal_places=2,
        null=True,
        blank=True,
        help_text=_("Réduction appliquée"),
    )

    # Dates de paiement
    date_paiement = models.DateTimeField(
        _("Date du paiement"), db_index=True, help_text=_("Date et heure du paiement")
    )

    # Statut du paiement
    STATUT_PAIEMENT_CHOICES = [
        ("Payé", _("Payé")),
        ("Remboursé", _("Remboursé")),
        ("Annulé", _("Annulé")),
        ("En attente", _("En attente")),
        ("Refusé", _("Refusé")),
    ]

    statut_paiement = models.CharField(
        _("Statut du paiement"),
        max_length=50,
        choices=STATUT_PAIEMENT_CHOICES,
        db_index=True,
        help_text=_("Statut de la transaction"),
    )

    # Versement (paiement à l'association)
    verse = models.BooleanField(
        _("Versé"),
        default=False,
        help_text=_("Indique si le montant a été versé à l'association"),
    )

    date_versement = models.DateField(
        _("Date du versement"),
        null=True,
        blank=True,
        help_text=_("Date de versement à l'association"),
    )

    # Informations du payeur
    nom_payeur = models.CharField(_("Nom du payeur"), max_length=255, db_index=True)

    prenom_payeur = models.CharField(_("Prénom du payeur"), max_length=255, blank=True)

    email_payeur = models.EmailField(
        _("Email du payeur"),
        max_length=255,
        db_index=True,
        help_text=_("Clé de réconciliation principale"),
    )

    date_naissance = models.DateField(_("Date de naissance"), null=True, blank=True)

    # Adresse du payeur
    adresse_payeur = models.TextField(_("Adresse du payeur"), blank=True)

    code_postal_payeur = models.CharField(
        _("Code postal du payeur"), max_length=10, blank=True
    )

    ville_payeur = models.CharField(_("Ville du payeur"), max_length=100, blank=True)

    pays_payeur = models.CharField(_("Pays du payeur"), max_length=100, blank=True)

    # Informations entreprise (si applicable)
    raison_sociale = models.CharField(
        _("Raison sociale"),
        max_length=255,
        blank=True,
        help_text=_("Nom de l'entreprise si paiement professionnel"),
    )

    siren = models.CharField(
        _("SIREN"),
        max_length=9,
        blank=True,
        help_text=_("Numéro SIREN de l'entreprise"),
    )

    forme_juridique = models.CharField(
        _("Forme juridique"),
        max_length=100,
        blank=True,
        help_text=_("SARL, SAS, Association, etc."),
    )

    # Informations sur la campagne
    campagne = models.CharField(
        _("Campagne"),
        max_length=255,
        db_index=True,
        help_text=_("Nom de la campagne HelloAsso"),
    )

    TYPE_CAMPAGNE_CHOICES = [
        ("Adhésion", _("Adhésion")),
        ("Don", _("Don")),
        ("Billetterie", _("Billetterie")),
        ("Crowdfunding", _("Crowdfunding")),
        ("Formulaire", _("Formulaire")),
    ]

    type_campagne = models.CharField(
        _("Type de campagne"),
        max_length=50,
        choices=TYPE_CAMPAGNE_CHOICES,
        db_index=True,
        help_text=_("Type de campagne HelloAsso"),
    )

    TYPE_PAIEMENT_CHOICES = [
        ("Paiement unique", _("Paiement unique")),
        ("Paiement récurrent", _("Paiement récurrent")),
    ]

    type_paiement = models.CharField(
        _("Type de paiement"),
        max_length=50,
        choices=TYPE_PAIEMENT_CHOICES,
        blank=True,
        help_text=_("Paiement unique ou récurrent"),
    )

    # Moyen de paiement
    MOYEN_PAIEMENT_CHOICES = [
        ("Carte bancaire", _("Carte bancaire")),
        ("Virement", _("Virement")),
        ("Chèque", _("Chèque")),
        ("Espèces", _("Espèces")),
        ("Prélèvement", _("Prélèvement")),
    ]

    moyen_paiement = models.CharField(
        _("Moyen de paiement"),
        max_length=50,
        choices=MOYEN_PAIEMENT_CHOICES,
        db_index=True,
    )

    # Documents
    url_attestation = models.URLField(
        _("URL Attestation"),
        max_length=500,
        blank=True,
        help_text=_("Lien vers l'attestation de paiement"),
    )

    recu_fiscal = models.CharField(
        _("Reçu fiscal"),
        max_length=10,
        blank=True,
        help_text=_("Oui/Non - Indique si un reçu fiscal est disponible"),
    )

    numero_recu = models.CharField(
        _("Numéro de reçu"),
        max_length=50,
        blank=True,
        help_text=_("Numéro du reçu fiscal"),
    )

    # Commentaire
    commentaire = models.TextField(
        _("Commentaire"),
        blank=True,
        help_text=_("Commentaire associé à la transaction"),
    )

    # Métadonnées d'importation
    date_importation = models.DateTimeField(
        _("Date d'importation"), default=timezone.now, db_index=True
    )

    fichier_source = models.CharField(
        _("Fichier source"),
        max_length=255,
        blank=True,
        help_text=_("Nom du fichier CSV source"),
    )

    ligne_source = models.PositiveIntegerField(
        _("Ligne source"),
        null=True,
        blank=True,
        help_text=_("Numéro de ligne dans le fichier CSV"),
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
        verbose_name = _("Paiement HelloAsso")
        verbose_name_plural = _("Paiements HelloAsso")
        db_table = "helloasso_payment"
        ordering = ["-date_paiement"]
        indexes = [
            models.Index(fields=["reference_commande"], name="idx_ha_pay_ref_cmd"),
            models.Index(fields=["reference_paiement"], name="idx_ha_pay_ref_pay"),
            models.Index(fields=["email_payeur"], name="idx_ha_pay_email"),
            models.Index(fields=["date_paiement"], name="idx_ha_pay_date"),
            models.Index(fields=["statut_paiement"], name="idx_ha_pay_statut"),
            models.Index(fields=["campagne"], name="idx_ha_pay_campagne"),
            models.Index(fields=["type_campagne"], name="idx_ha_pay_type"),
            models.Index(fields=["date_importation"], name="idx_ha_pay_import"),
            models.Index(fields=["statut_traitement"], name="idx_ha_pay_trait"),
        ]
        constraints = [
            models.CheckConstraint(
                check=models.Q(montant_total__gte=0), name="ha_pay_montant_positif"
            ),
        ]

    def __str__(self):
        return f"HelloAsso Payment - {self.reference_paiement} - {self.email_payeur}"

    @property
    def est_traite(self):
        """Retourne True si l'import a été traité avec succès."""
        return self.statut_traitement == "traite"

    @property
    def a_erreur(self):
        """Retourne True si le traitement a généré une erreur."""
        return self.statut_traitement == "erreur"

    @property
    def paiement_valide(self):
        """Retourne True si le paiement est validé."""
        return self.statut_paiement == "Payé"

    @property
    def paiement_verse(self):
        """Retourne True si le paiement a été versé à l'association."""
        return self.verse and self.date_versement is not None

    @property
    def nom_complet_payeur(self):
        """Retourne le nom complet du payeur."""
        if self.prenom_payeur:
            return f"{self.prenom_payeur} {self.nom_payeur}"
        return self.nom_payeur

    @property
    def est_adhesion(self):
        """Retourne True si c'est une adhésion."""
        return self.type_campagne == "Adhésion"

    @property
    def est_don(self):
        """Retourne True si c'est un don."""
        return self.type_campagne == "Don"

    @property
    def montant_net(self):
        """Retourne le montant net après réduction."""
        montant = self.montant_total
        if self.montant_code_promo:
            montant -= self.montant_code_promo
        return montant

    @property
    def a_recu_fiscal(self):
        """Retourne True si un reçu fiscal est disponible."""
        return self.recu_fiscal and self.recu_fiscal.lower() in [
            "oui",
            "yes",
            "1",
            "true",
        ]

    def get_adresse_complete(self):
        """Retourne l'adresse complète formatée."""
        parts = [
            self.adresse_payeur,
            f"{self.code_postal_payeur} {self.ville_payeur}".strip(),
            self.pays_payeur,
        ]
        return ", ".join([p for p in parts if p])
