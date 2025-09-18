"""
Module Common - Modèles génériques partagés
Contient les données fondamentales réutilisables dans tout le système
"""

import logging
from django.db import models
from django.core.validators import RegexValidator
from django.utils.translation import gettext_lazy as _
from apps.core.models import BaseModel


logger = logging.getLogger(__name__)

# Validateurs pour les codes postaux
POSTAL_RE_FR = RegexValidator(r"^\d{2}\s?\d{3}$", "Code postal français invalide")
POSTAL_RE_INT = RegexValidator(r"^[A-Z0-9\s\-]{3,10}$", "Code postal invalide")


class Pays(BaseModel):
    """
    Référentiel des pays ISO 3166

    Table de référence pour tous les pays du monde avec leurs codes ISO
    """

    code_iso = models.CharField(
        _("Code ISO"),
        max_length=2,
        unique=True,
        help_text=_("Code pays ISO 3166-1 alpha-2 (ex: FR, DE, ES)"),
        db_index=True,
    )

    nom = models.CharField(
        _("Nom du pays"),
        max_length=100,
        help_text=_("Nom officiel du pays en français"),
    )

    nom_anglais = models.CharField(
        _("Nom anglais"),
        max_length=100,
        blank=True,
        help_text=_("Nom du pays en anglais"),
    )

    code_iso3 = models.CharField(
        _("Code ISO 3 lettres"),
        max_length=3,
        blank=True,
        help_text=_("Code pays ISO 3166-1 alpha-3 (ex: FRA, DEU)"),
    )

    code_numerique = models.CharField(
        _("Code numérique"),
        max_length=3,
        blank=True,
        help_text=_("Code pays ISO 3166-1 numérique"),
    )

    # Informations géographiques
    continent = models.CharField(
        _("Continent"),
        max_length=50,
        blank=True,
        choices=[
            ("europe", _("Europe")),
            ("asie", _("Asie")),
            ("afrique", _("Afrique")),
            ("amerique_nord", _("Amérique du Nord")),
            ("amerique_sud", _("Amérique du Sud")),
            ("oceanie", _("Océanie")),
            ("antarctique", _("Antarctique")),
        ],
        help_text=_("Continent du pays"),
    )

    # Informations économiques
    devise_code = models.CharField(
        _("Code devise"),
        max_length=3,
        blank=True,
        help_text=_("Code ISO 4217 de la devise principale (ex: EUR, USD)"),
    )

    devise_nom = models.CharField(
        _("Nom de la devise"),
        max_length=50,
        blank=True,
        help_text=_("Nom de la devise (ex: Euro, Dollar américain)"),
    )

    # Métadonnées
    is_ue = models.BooleanField(
        _("Union Européenne"),
        default=False,
        help_text=_("Indique si le pays fait partie de l'UE"),
    )

    is_zone_euro = models.BooleanField(
        _("Zone Euro"), default=False, help_text=_("Indique si le pays utilise l'Euro")
    )

    prefixe_telephone = models.CharField(
        _("Préfixe téléphonique"),
        max_length=10,
        blank=True,
        help_text=_("Indicatif téléphonique international (ex: +33)"),
    )

    class Meta:
        verbose_name = _("2.1 - Pays")
        verbose_name_plural = _("2.1 - Pays")
        db_table = "common_pays"
        ordering = ["nom"]
        indexes = [
            models.Index(fields=["code_iso"]),
            models.Index(fields=["nom"]),
            models.Index(fields=["continent"]),
            models.Index(fields=["is_ue", "is_zone_euro"]),
        ]

    def __str__(self):
        return f"{self.nom} ({self.code_iso})"

    def clean(self):
        """Validation personnalisée"""
        super().clean()

        # Normalisation des codes
        if self.code_iso:
            self.code_iso = self.code_iso.upper()

        if self.code_iso3:
            self.code_iso3 = self.code_iso3.upper()

        if self.devise_code:
            self.devise_code = self.devise_code.upper()

    @property
    def nom_complet(self):
        """Retourne le nom avec le code ISO"""
        return f"{self.nom} ({self.code_iso})"

    @classmethod
    def get_pays_defaut(cls):
        """Retourne le pays par défaut (France)"""
        return cls.objects.get_or_create(
            code_iso="FR",
            defaults={
                "nom": "France",
                "nom_anglais": "France",
                "code_iso3": "FRA",
                "code_numerique": "250",
                "continent": "europe",
                "devise_code": "EUR",
                "devise_nom": "Euro",
                "is_ue": True,
                "is_zone_euro": True,
                "prefixe_telephone": "+33",
            },
        )[0]


class CodePostal(BaseModel):
    """
    Cache des codes postaux valides par pays

    Table de référence pour optimiser la validation des codes postaux
    """

    pays = models.ForeignKey(
        Pays,
        on_delete=models.CASCADE,
        related_name="codes_postaux",
        verbose_name=_("Pays"),
    )

    code = models.CharField(
        _("Code postal"), max_length=12, help_text=_("Code postal normalisé")
    )

    ville = models.CharField(
        _("Ville"), max_length=80, blank=True, help_text=_("Ville principale associée")
    )

    region = models.CharField(
        _("Région"),
        max_length=80,
        blank=True,
        help_text=_("Région, département ou état"),
    )

    # Géolocalisation approximative
    latitude = models.DecimalField(
        _("Latitude"), max_digits=9, decimal_places=6, null=True, blank=True
    )

    longitude = models.DecimalField(
        _("Longitude"), max_digits=9, decimal_places=6, null=True, blank=True
    )

    is_valide = models.BooleanField(
        _("Code valide"),
        default=True,
        help_text=_("Indique si ce code postal est toujours valide"),
    )

    class Meta:
        verbose_name = _("2.2 - Code postal")
        verbose_name_plural = _("2.2 - Codes postaux")
        db_table = "common_code_postal"
        ordering = ["pays", "code"]
        indexes = [
            models.Index(fields=["pays", "code"]),
            models.Index(fields=["code", "ville"]),
            models.Index(fields=["is_valide"]),
        ]
        constraints = [
            models.UniqueConstraint(
                fields=["pays", "code", "ville"], name="unique_code_postal_pays_ville"
            )
        ]

    def __str__(self):
        if self.ville:
            return f"{self.code} {self.ville} ({self.pays.code_iso})"
        return f"{self.code} ({self.pays.code_iso})"

    @classmethod
    def valider_code_postal(cls, code, pays_code="FR"):
        """Valide un code postal pour un pays donné"""
        try:
            pays = Pays.objects.get(code_iso=pays_code)
            return cls.objects.filter(pays=pays, code=code, is_valide=True).exists()
        except Pays.DoesNotExist:
            return False


class Adresse(BaseModel):
    """
    Adresse géographique générique, réutilisable partout dans le système

    Modèle de base pour toutes les adresses (tiers, établissements, etc.)
    """

    ligne1 = models.CharField(
        _("Ligne 1"),
        max_length=128,
        help_text=_("Première ligne d'adresse (numéro et rue)"),
    )

    ligne2 = models.CharField(
        _("Ligne 2"),
        max_length=128,
        blank=True,
        help_text=_("Complément d'adresse (bâtiment, étage, etc.)"),
    )

    code_postal = models.CharField(
        _("Code postal"),
        max_length=12,
        help_text=_("Code postal (format selon le pays)"),
    )

    ville = models.CharField(_("Ville"), max_length=80, help_text=_("Nom de la ville"))

    pays = models.ForeignKey(
        Pays,
        on_delete=models.PROTECT,
        #default=lambda: Pays.get_pays_defaut().pk,
        #default= "FR",
        verbose_name=_("Pays"),
        help_text=_("Pays de l'adresse"),
    )

    region_etat = models.CharField(
        _("Région/État"),
        max_length=80,
        blank=True,
        help_text=_("Région, état ou province"),
    )

    # Géolocalisation
    latitude = models.DecimalField(
        _("Latitude"),
        max_digits=9,
        decimal_places=6,
        null=True,
        blank=True,
        help_text=_("Latitude GPS (optionnel)"),
    )

    longitude = models.DecimalField(
        _("Longitude"),
        max_digits=9,
        decimal_places=6,
        null=True,
        blank=True,
        help_text=_("Longitude GPS (optionnel)"),
    )

    # Métadonnées de validation
    is_verified = models.BooleanField(
        _("Adresse vérifiée"),
        default=False,
        help_text=_("Indique si l'adresse a été vérifiée"),
    )

    verification_source = models.CharField(
        _("Source de vérification"),
        max_length=50,
        blank=True,
        help_text=_("Service utilisé pour vérifier l'adresse"),
    )

    date_verification = models.DateTimeField(
        _("Date de vérification"),
        null=True,
        blank=True,
        help_text=_("Date de la dernière vérification"),
    )

    class Meta:
        verbose_name = _("2.3 - Adresse")
        verbose_name_plural = _("2.3 - Adresses")
        db_table = "common_adresse"
        ordering = ["ville", "ligne1"]
        indexes = [
            models.Index(fields=["pays", "code_postal"]),
            models.Index(fields=["ville"]),
            models.Index(fields=["code_postal", "ville"]),
            models.Index(fields=["is_verified"]),
            models.Index(fields=["latitude", "longitude"]),
        ]

    def __str__(self):
        return f"{self.ligne1}, {self.code_postal} {self.ville} ({self.pays.code_iso})"

    def clean(self):
        """Validation personnalisée selon le pays"""
        super().clean()

        # Validation du code postal selon le pays
        if self.pays and self.pays.code_iso == "FR" and self.code_postal:
            try:
                POSTAL_RE_FR(self.code_postal)
            except ValidationError:
                raise ValidationError(
                    {
                        "code_postal": _(
                            "Code postal français invalide (format: 12345 ou 12 345)"
                        )
                    }
                )

        # Normalisation des données
        if self.ville:
            self.ville = self.ville.title()

    @property
    def adresse_complete(self):
        """Retourne l'adresse formatée sur plusieurs lignes"""
        lignes = [self.ligne1]
        if self.ligne2:
            lignes.append(self.ligne2)
        lignes.append(f"{self.code_postal} {self.ville}")
        if self.region_etat:
            lignes.append(self.region_etat)
        lignes.append(str(self.pays.nom))
        return "\n".join(lignes)

    @property
    def adresse_une_ligne(self):
        """Retourne l'adresse formatée sur une seule ligne"""
        parties = [self.ligne1]
        if self.ligne2:
            parties.append(self.ligne2)
        parties.append(f"{self.code_postal} {self.ville}")
        if self.region_etat and self.pays.code_iso != "FR":
            parties.append(self.region_etat)
        if self.pays.code_iso != "FR":
            parties.append(self.pays.nom)
        return ", ".join(parties)

    @property
    def has_coordinates(self):
        """Vérifie si l'adresse a des coordonnées GPS"""
        return self.latitude is not None and self.longitude is not None

    def est_en_france(self):
        """Vérifie si l'adresse est en France"""
        return self.pays.code_iso == "FR"

    def est_en_ue(self):
        """Vérifie si l'adresse est dans l'UE"""
        return self.pays.is_ue
