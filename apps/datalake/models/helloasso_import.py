from django.db import models
from django.utils import timezone
from django.utils.translation import gettext_lazy as _


class HelloAssoImport(models.Model):
    """
    Modèle pour l'importation des données HelloAsso (paiements et adhésions).
    Table de transit basée sur le cahier des charges Divalt.
    """
    
    # Données automatiques
    source_data_formulaire = models.CharField(
        _("Source des données du formulaire"),
        max_length=50,
        blank=True,
        help_text=_("Source des données")
    )
    
    heure_de_debut = models.DateTimeField(
        _("Heure de début"),
        default=timezone.now
    )
    
    heure_de_fin = models.DateTimeField(
        _("Heure de fin"),
        null=True,
        blank=True
    )
    
    adresse_de_messagerie = models.EmailField(
        _("Adresse de messagerie"),
        max_length=255,
        db_index=True,
        help_text=_("Clé de réconciliation principale")
    )
    
    # Informations personnelles
    civilite = models.CharField(
        _("Civilité"),
        max_length=10,
        blank=True
    )
    
    prenoms = models.CharField(
        _("Prénoms"),
        max_length=100,
        blank=True
    )
    
    noms = models.CharField(
        _("Noms"),
        max_length=100,
        blank=True
    )
    
    date_de_naissance = models.DateField(
        _("Date de naissance"),
        null=True,
        blank=True
    )
    
    pays_d_origine = models.CharField(
        _("Pays d'origine"),
        max_length=100,
        blank=True
    )
    
    nationalite_1 = models.CharField(
        _("Nationalité 1"),
        max_length=100,
        blank=True
    )
    
    nationalite_2 = models.CharField(
        _("Nationalité 2"),
        max_length=100,
        blank=True
    )
    
    nationalite_3 = models.CharField(
        _("Nationalité 3"),
        max_length=100,
        blank=True
    )
    
    pays_de_residence = models.CharField(
        _("Pays de résidence"),
        max_length=100,
        blank=True
    )
    
    departement_de_residence = models.CharField(
        _("Département de résidence"),
        max_length=100,
        blank=True
    )
    
    ville_de_residence = models.CharField(
        _("Ville de résidence"),
        max_length=100,
        blank=True
    )
    
    # Coordonnées et réseaux sociaux
    adresse_mail_personnelle = models.EmailField(
        _("Adresse mail personnelle"),
        max_length=255,
        blank=True,
        db_index=True
    )
    
    adresse_postale = models.CharField(
        _("Adresse postale"),
        max_length=255,
        blank=True
    )
    
    numero_de_telephone_principal = models.CharField(
        _("Numéro de téléphone principal"),
        max_length=20,
        blank=True
    )
    
    numero_telephone_whatsapp = models.CharField(
        _("Numéro WhatsApp"),
        max_length=20,
        blank=True
    )
    
    autre_numero_de_telephone = models.CharField(
        _("Autre numéro de téléphone"),
        max_length=20,
        blank=True
    )
    
    compte_linkedin = models.CharField(
        _("Compte LinkedIn"),
        max_length=255,
        blank=True
    )
    
    compte_facebook = models.CharField(
        _("Compte Facebook"),
        max_length=100,
        blank=True
    )
    
    compte_instagram = models.CharField(
        _("Compte Instagram"),
        max_length=100,
        blank=True
    )
    
    compte_twitter = models.CharField(
        _("Compte Twitter"),
        max_length=100,
        blank=True
    )
    
    # Adhésion et motivation
    recommande_par_quelquun = models.BooleanField(
        _("Recommandé par quelqu'un"),
        default=False
    )
    
    nom_et_prenom_recommandation = models.CharField(
        _("Nom et prénom recommandation"),
        max_length=200,
        blank=True
    )
    
    rejoint_suite_a_evenement = models.BooleanField(
        _("Rejoint suite à un événement"),
        default=False
    )
    
    nom_evenement = models.CharField(
        _("Nom de l'événement"),
        max_length=255,
        blank=True
    )
    
    equipes_souhaitees = models.CharField(
        _("Équipes souhaitées"),
        max_length=255,
        blank=True
    )
    
    motivations = models.TextField(
        _("Motivations"),
        blank=True
    )
    
    centres_interets = models.TextField(
        _("Centres d'intérêts"),
        blank=True
    )
    
    # Informations professionnelles et éducatives
    statut_actuel = models.CharField(
        _("Statut actuel"),
        max_length=50,
        blank=True
    )
    
    secteurs_activites = models.CharField(
        _("Secteurs d'activités"),
        max_length=255,
        blank=True
    )
    
    nom_entreprise = models.CharField(
        _("Nom de l'entreprise"),
        max_length=100,
        blank=True
    )
    
    poste_actuel = models.CharField(
        _("Poste actuel"),
        max_length=100,
        blank=True
    )
    
    activite_annexe = models.BooleanField(
        _("Activité annexe"),
        default=False
    )
    
    domaines_etudes = models.CharField(
        _("Domaines d'études"),
        max_length=255,
        blank=True
    )
    
    derniers_ecoles = models.TextField(
        _("Dernières écoles"),
        blank=True
    )
    
    derniers_diplomes = models.TextField(
        _("Derniers diplômes"),
        blank=True
    )
    
    # Informations de paiement (spécifiques HelloAsso)
    canal_adhesion = models.CharField(
        _("Canal d'adhésion"),
        max_length=50,
        blank=True
    )
    
    reference_paiement = models.CharField(
        _("Référence de paiement"),
        max_length=100,
        blank=True,
        db_index=True,
        help_text=_("Clé de réconciliation pour les paiements")
    )
    
    # Consentement
    consentement = models.BooleanField(
        _("Consentement"),
        default=False
    )
    
    # Champs spécifiques HelloAsso (données de paiement)
    payment_id = models.CharField(
        _("ID de paiement"),
        max_length=100,
        unique=True,
        null=True,
        blank=True,
        db_index=True,
        help_text=_("ID unique HelloAsso")
    )
    
    montant_paiement = models.DecimalField(
        _("Montant du paiement"),
        max_digits=10,
        decimal_places=2,
        null=True,
        blank=True
    )
    
    devise_paiement = models.CharField(
        _("Devise du paiement"),
        max_length=3,
        default='EUR'
    )
    
    STATUT_PAIEMENT_CHOICES = [
        ('Authorized', _('Autorisé')),
        ('Captured', _('Capturé')),
        ('Refunded', _('Remboursé')),
        ('Canceled', _('Annulé')),
        ('Pending', _('En attente')),
    ]
    
    statut_paiement = models.CharField(
        _("Statut du paiement"),
        max_length=50,
        choices=STATUT_PAIEMENT_CHOICES,
        blank=True,
        db_index=True,
        help_text=_("'Authorized', 'Captured', 'Refunded', etc.")
    )
    
    date_paiement = models.DateTimeField(
        _("Date de paiement"),
        null=True,
        blank=True,
        db_index=True
    )
    
    MODE_PAIEMENT_CHOICES = [
        ('Card', _('Carte')),
        ('Transfer', _('Virement')),
        ('Check', _('Chèque')),
        ('Cash', _('Espèces')),
        ('Other', _('Autre')),
    ]
    
    mode_paiement = models.CharField(
        _("Mode de paiement"),
        max_length=50,
        choices=MODE_PAIEMENT_CHOICES,
        blank=True,
        help_text=_("'Card', 'Transfer', 'Check', etc.")
    )
    
    nom_payeur = models.CharField(
        _("Nom du payeur"),
        max_length=255,
        blank=True
    )
    
    email_payeur = models.EmailField(
        _("Email du payeur"),
        max_length=255,
        blank=True
    )
    
    # Informations sur l'adhésion HelloAsso
    type_adhesion = models.CharField(
        _("Type d'adhésion"),
        max_length=100,
        blank=True,
        help_text=_("Type d'adhésion souscrite")
    )
    
    duree_adhesion = models.PositiveIntegerField(
        _("Durée d'adhésion"),
        null=True,
        blank=True,
        help_text=_("En mois")
    )
    
    date_debut_adhesion = models.DateField(
        _("Date de début d'adhésion"),
        null=True,
        blank=True
    )
    
    date_fin_adhesion = models.DateField(
        _("Date de fin d'adhésion"),
        null=True,
        blank=True
    )
    
    renouvellement = models.BooleanField(
        _("Renouvellement"),
        default=False
    )
    
    # Métadonnées d'importation
    date_importation = models.DateTimeField(
        _("Date d'importation"),
        default=timezone.now,
        db_index=True
    )
    
    fichier_source = models.CharField(
        _("Fichier source"),
        max_length=255,
        blank=True
    )
    
    ligne_source = models.PositiveIntegerField(
        _("Ligne source"),
        null=True,
        blank=True
    )
    
    STATUT_TRAITEMENT_CHOICES = [
        ('en_attente', _('En attente')),
        ('traite', _('Traité')),
        ('erreur', _('Erreur')),
    ]
    
    statut_traitement = models.CharField(
        _("Statut de traitement"),
        max_length=50,
        choices=STATUT_TRAITEMENT_CHOICES,
        default='en_attente',
        db_index=True
    )
    
    notes_erreur = models.TextField(
        _("Notes d'erreur"),
        blank=True
    )
    
    class Meta:
        verbose_name = _("Import HelloAsso")
        verbose_name_plural = _("Imports HelloAsso")
        db_table = 'helloasso_import'
        ordering = ['-date_importation']
        indexes = [
            models.Index(fields=['adresse_de_messagerie'], name='idx_hello_email'),
            models.Index(fields=['adresse_mail_personnelle'], name='idx_hello_email_perso'),
            models.Index(fields=['payment_id'], name='idx_hello_payment_id'),
            models.Index(fields=['reference_paiement'], name='idx_hello_reference'),
            models.Index(fields=['date_paiement'], name='idx_hello_date_paiement'),
            models.Index(fields=['statut_paiement'], name='idx_hello_statut_paiement'),
            models.Index(fields=['date_importation'], name='idx_hello_date'),
            models.Index(fields=['statut_traitement'], name='idx_hello_statut'),
        ]
    
    def __str__(self):
        return f"HelloAsso - {self.adresse_de_messagerie} ({self.date_importation.strftime('%Y-%m-%d')})"
    
    @property
    def est_traite(self):
        """Retourne True si l'import a été traité avec succès."""
        return self.statut_traitement == 'traite'
    
    @property
    def a_erreur(self):
        """Retourne True si le traitement a généré une erreur."""
        return self.statut_traitement == 'erreur'
    
    @property
    def paiement_valide(self):
        """Retourne True si le paiement est valide (autorisé ou capturé)."""
        return self.statut_paiement in ['Authorized', 'Captured']
    
    @property
    def adhesion_active(self):
        """Retourne True si l'adhésion est encore active."""
        if not self.date_fin_adhesion:
            return False
        return self.date_fin_adhesion >= timezone.now().date()
