from django.db import models
from django.utils import timezone
from django.utils.translation import gettext_lazy as _


class FormulaireImport(models.Model):
    """
    Modèle pour l'importation des données du formulaire d'adhésion.
    Table de transit basée sur le cahier des charges Divalt.
    """
    
    # Champs automatiques du formulaire
    heure_debut = models.DateTimeField(
        _("Heure de début"),
        null=True,
        blank=True,
        help_text=_("Heure de début de remplissage du formulaire")
    )
    
    heure_fin = models.DateTimeField(
        _("Heure de fin"),
        null=True,
        blank=True,
        help_text=_("Heure de fin de remplissage du formulaire")
    )
    
    adresse_messagerie = models.EmailField(
        _("Adresse de messagerie"),
        max_length=255,
        db_index=True,
        help_text=_("Email utilisé comme clé de réconciliation principale")
    )
    
    nom = models.CharField(
        _("Nom"),
        max_length=255,
        blank=True,
        help_text=_("Nom de famille")
    )
    
    # Informations générales
    civilite = models.CharField(
        _("Civilité"),
        max_length=20,
        blank=True,
        help_text=_("M., Mme, Dr., etc.")
    )
    
    prenoms = models.CharField(
        _("Prénoms"),
        max_length=100,
        blank=True,
        help_text=_("Tous les prénoms")
    )
    
    noms = models.CharField(
        _("Noms"),
        max_length=100,
        blank=True,
        help_text=_("Noms de famille complets")
    )
    
    date_naissance = models.DateField(
        _("Date de naissance"),
        null=True,
        blank=True
    )
    
    pays_origine = models.CharField(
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
    
    pays_residence = models.CharField(
        _("Pays de résidence"),
        max_length=100,
        blank=True
    )
    
    departement_residence = models.CharField(
        _("Département de résidence"),
        max_length=100,
        blank=True
    )
    
    ville_residence = models.CharField(
        _("Ville de résidence"),
        max_length=100,
        blank=True
    )
    
    # Intérêt pour les activités de Diversité Alternative
    recommande_par_quelquun = models.CharField(
        _("Recommandé par quelqu'un"),
        max_length=10,
        choices=[('Oui', 'Oui'), ('Non', 'Non')],
        blank=True,
        help_text=_("'Oui' ou 'Non'")
    )
    
    nom_prenom_recommandant = models.TextField(
        _("Nom et prénom du recommandant"),
        blank=True
    )
    
    rejoint_suite_evenement = models.CharField(
        _("Rejoint suite à un événement"),
        max_length=10,
        choices=[('Oui', 'Oui'), ('Non', 'Non')],
        blank=True,
        help_text=_("'Oui' ou 'Non'")
    )
    
    nom_evenement = models.TextField(
        _("Nom de l'événement"),
        blank=True
    )
    
    equipes_souhaitees = models.TextField(
        _("Équipes souhaitées"),
        blank=True
    )
    
    motivations_rejoindre = models.TextField(
        _("Motivations pour rejoindre"),
        blank=True
    )
    
    # Informations professionnelles
    statut_actuel = models.CharField(
        _("Statut actuel"),
        max_length=100,
        blank=True
    )
    
    secteurs_activites = models.TextField(
        _("Secteurs d'activités"),
        blank=True
    )
    
    nom_entreprise = models.CharField(
        _("Nom de l'entreprise"),
        max_length=255,
        blank=True
    )
    
    poste_occupe = models.CharField(
        _("Poste occupé"),
        max_length=255,
        blank=True
    )
    
    activite_annexe = models.CharField(
        _("Activité annexe"),
        max_length=10,
        choices=[('Oui', 'Oui'), ('Non', 'Non')],
        blank=True,
        help_text=_("'Oui' ou 'Non'")
    )
    
    domaines_etude_professionnel = models.TextField(
        _("Domaines d'étude professionnels"),
        blank=True
    )
    
    trois_dernieres_ecoles = models.TextField(
        _("Trois dernières écoles"),
        blank=True
    )
    
    trois_derniers_diplomes = models.TextField(
        _("Trois derniers diplômes"),
        blank=True
    )
    
    centres_interets = models.TextField(
        _("Centres d'intérêts"),
        blank=True
    )
    
    # Contacts et réseaux sociaux
    adresse_mail_personnelle = models.EmailField(
        _("Adresse mail personnelle"),
        max_length=255,
        blank=True,
        db_index=True
    )
    
    adresse_postale = models.TextField(
        _("Adresse postale"),
        blank=True
    )
    
    numero_telephone_principal = models.CharField(
        _("Numéro de téléphone principal"),
        max_length=50,
        blank=True
    )
    
    numero_whatsapp = models.CharField(
        _("Numéro WhatsApp"),
        max_length=50,
        blank=True
    )
    
    autre_numero_telephone = models.CharField(
        _("Autre numéro de téléphone"),
        max_length=50,
        blank=True
    )
    
    compte_linkedin = models.TextField(
        _("Compte LinkedIn"),
        blank=True
    )
    
    compte_facebook = models.TextField(
        _("Compte Facebook"),
        blank=True
    )
    
    compte_instagram = models.TextField(
        _("Compte Instagram"),
        blank=True
    )
    
    compte_twitter = models.TextField(
        _("Compte Twitter"),
        blank=True
    )
    
    # Informations de paiement et consentement
    canal_paiement_adhesion = models.CharField(
        _("Canal de paiement de l'adhésion"),
        max_length=100,
        blank=True
    )
    
    reference_paiement = models.CharField(
        _("Référence de paiement"),
        max_length=100,
        blank=True,
        db_index=True,
        help_text=_("Référence de paiement pour réconciliation avec HelloAsso")
    )
    
    consentement_collecte_donnees = models.CharField(
        _("Consentement collecte de données"),
        max_length=10,
        choices=[('OUI', 'OUI'), ('NON', 'NON')],
        blank=True,
        help_text=_("'OUI' ou 'NON'")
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
        blank=True,
        help_text=_("Détails des erreurs de traitement")
    )
    
    class Meta:
        verbose_name = _("Import Formulaire")
        verbose_name_plural = _("Imports Formulaire")
        db_table = 'formulaire_import'
        ordering = ['-date_importation']
        indexes = [
            models.Index(fields=['adresse_messagerie'], name='idx_form_email'),
            models.Index(fields=['adresse_mail_personnelle'], name='idx_form_email_perso'),
            models.Index(fields=['date_importation'], name='idx_form_date'),
            models.Index(fields=['statut_traitement'], name='idx_form_statut'),
        ]
    
    def __str__(self):
        return f"Formulaire - {self.adresse_messagerie} ({self.date_importation.strftime('%Y-%m-%d')})"
    
    @property
    def est_traite(self):
        """Retourne True si le formulaire a été traité avec succès."""
        return self.statut_traitement == 'traite'
    
    @property
    def a_erreur(self):
        """Retourne True si le traitement a généré une erreur."""
        return self.statut_traitement == 'erreur'
