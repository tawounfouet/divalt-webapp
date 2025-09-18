from django.contrib.auth.models import BaseUserManager
from django.core.exceptions import ValidationError
from django.core.validators import validate_email
from django.utils.translation import gettext_lazy as _


class UserManager(BaseUserManager):
    """
    Manager générique réutilisable pour des projets SaaS Django avec email comme identifiant.

    Hypothèses possibles sur le modèle User associé :
      - Champs obligatoires : email, is_active, is_staff, is_superuser
      - Champs facultatifs : first_name, last_name, is_customer (bool), rôle / plan (ex: plan_code)

    Les méthodes conditionnelles (ex: customers) retournent un queryset vide si le champ attendu n'existe pas
    pour rester réutilisable dans différents projets sans modification.
    """

    def _create_user(self, email, password, **extra_fields):
        """Crée et sauvegarde un utilisateur avec l'email et le mot de passe donnés."""
        if not email:
            raise ValueError(_("L'adresse email est obligatoire"))
        email = self.normalize_email(email)
        try:
            validate_email(email)
        except ValidationError:
            raise ValueError(_("Adresse email invalide"))
        user = self.model(email=email, **extra_fields)
        user.set_password(password)
        user.save(using=self._db)
        return user

    def create_user(self, email, password=None, **extra_fields):
        """Crée un utilisateur standard."""
        extra_fields.setdefault("is_staff", False)
        extra_fields.setdefault("is_superuser", False)
        extra_fields.setdefault("is_active", True)
        return self._create_user(email, password, **extra_fields)

    def create_customer(self, email, password=None, **extra_fields):
        """
        Crée un utilisateur client (si le modèle possède un champ booléen is_customer).
        Si le champ n'existe pas, se comporte comme create_user.
        """
        if hasattr(self.model, "is_customer"):
            extra_fields.setdefault("is_customer", True)
        return self.create_user(email, password, **extra_fields)

    def create_staff_user(self, email, password=None, **extra_fields):
        """Crée un utilisateur interne (staff)."""
        extra_fields.setdefault("is_staff", True)
        extra_fields.setdefault("is_superuser", False)
        extra_fields.setdefault("is_active", True)
        if extra_fields.get("is_staff") is not True:
            raise ValueError(_("Un utilisateur staff doit avoir is_staff=True"))
        return self._create_user(email, password, **extra_fields)

    def create_superuser(self, email, password=None, **extra_fields):
        """Crée un superutilisateur (administrateur plateforme)."""
        extra_fields.setdefault("is_staff", True)
        extra_fields.setdefault("is_superuser", True)
        extra_fields.setdefault("is_active", True)
        if extra_fields.get("is_staff") is not True:
            raise ValueError(_("Un superutilisateur doit avoir is_staff=True"))
        if extra_fields.get("is_superuser") is not True:
            raise ValueError(_("Un superutilisateur doit avoir is_superuser=True"))
        return self._create_user(email, password, **extra_fields)

    def get_by_natural_key(self, email):
        """Récupère un utilisateur par son email (clé naturelle, insensible à la casse)."""
        return self.get(email__iexact=email)

    # ---- Query helpers génériques ----
    def active(self):
        """Retourne les utilisateurs actifs."""
        return self.filter(is_active=True)

    def inactive(self):
        """Retourne les utilisateurs inactifs."""
        return self.filter(is_active=False)

    def staff(self):
        """Retourne les utilisateurs du staff."""
        return self.filter(is_staff=True, is_active=True)

    def superusers(self):
        """Retourne les superutilisateurs."""
        return self.filter(is_superuser=True)

    def customers(self):
        """
        Retourne les clients si le champ is_customer existe, sinon queryset vide.
        Permet d'utiliser la même base manager sur des projets sans notion de client explicite.
        """
        if hasattr(self.model, "is_customer"):
            return self.filter(is_customer=True, is_active=True)
        return self.none()

    def internal(self):
        """Retourne les utilisateurs internes (staff ou superuser)."""
        from django.db.models import Q

        return self.filter(is_active=True).filter(
            Q(is_staff=True) | Q(is_superuser=True)
        )

    def search(self, query):
        """Recherche par prénom, nom ou email (insensible à la casse)."""
        from django.db.models import Q

        if not query:
            return self.none()
        filters = Q(email__icontains=query)
        if hasattr(self.model, "first_name"):
            filters |= Q(first_name__icontains=query)
        if hasattr(self.model, "last_name"):
            filters |= Q(last_name__icontains=query)
        return self.filter(filters).distinct()
