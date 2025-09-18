from django.core.management.base import BaseCommand, CommandError
from django.core.exceptions import ValidationError
from django.utils.translation import gettext as _
from apps.authentication.models import User
import logging

logger = logging.getLogger(__name__)


class Command(BaseCommand):
    """
    Commande de management pour créer/initialiser un superuser par défaut.

    Usage:
        python manage.py init_superuser
        python manage.py init_superuser --force
        python manage.py init_superuser --email admin@mycompany.com --username admin --password mysecretpassword
    """

    help = "Crée ou met à jour le superuser par défaut pour l'administration"

    def add_arguments(self, parser):
        """Définit les arguments de la commande."""
        parser.add_argument(
            "--email",
            type=str,
            default="admin@example.com",
            help="Adresse email du superuser (défaut: admin@example.com)",
        )

        parser.add_argument(
            "--username",
            type=str,
            default="admin",
            help="Nom d'utilisateur du superuser (défaut: admin)",
        )

        parser.add_argument(
            "--password",
            type=str,
            default="admin",
            help="Mot de passe du superuser (défaut: admin)",
        )

        parser.add_argument(
            "--force",
            action="store_true",
            help="Force la mise à jour du superuser s'il existe déjà",
        )

        parser.add_argument(
            "--update-password",
            action="store_true",
            help="Met à jour uniquement le mot de passe si l'utilisateur existe",
        )

    def handle(self, *args, **options):
        """Exécute la commande."""
        email = options["email"]
        username = options["username"]
        password = options["password"]
        force = options["force"]
        update_password = options["update_password"]

        try:
            # Vérifier si un utilisateur avec cet email existe déjà
            try:
                existing_user = User.objects.get(email=email)

                if update_password:
                    # Mise à jour du mot de passe uniquement
                    existing_user.set_password(password)
                    existing_user.save()
                    self.stdout.write(
                        self.style.SUCCESS(
                            f"Mot de passe mis à jour pour l'utilisateur: {email}"
                        )
                    )
                    return

                if not force:
                    self.stdout.write(
                        self.style.WARNING(
                            f"Un utilisateur avec l'email '{email}' existe déjà.\n"
                            f"Utilisez --force pour le mettre à jour ou --update-password "
                            f"pour changer uniquement le mot de passe."
                        )
                    )
                    return

                # Mise à jour complète de l'utilisateur existant
                existing_user.username = username
                existing_user.set_password(password)
                existing_user.is_superuser = True
                existing_user.is_staff = True
                existing_user.is_active = True
                existing_user.save()

                self.stdout.write(
                    self.style.SUCCESS(
                        f"Superuser mis à jour avec succès:\n"
                        f"  Email: {email}\n"
                        f"  Username: {username}\n"
                        f"  Status: Superuser actif"
                    )
                )

                logger.info(f"Superuser mis à jour: {email}")

            except User.DoesNotExist:
                # Créer un nouveau superuser
                user = User.objects.create_superuser(
                    email=email, password=password, username=username
                )

                self.stdout.write(
                    self.style.SUCCESS(
                        f"Superuser créé avec succès:\n"
                        f"  Email: {email}\n"
                        f"  Username: {username}\n"
                        f"  Status: Superuser actif\n"
                        f"  ID: {user.id}"
                    )
                )

                logger.info(f"Nouveau superuser créé: {email}")

                # Afficher un avertissement sur le mot de passe par défaut
                if password == "admin":
                    self.stdout.write(
                        self.style.WARNING(
                            "\n⚠️  ATTENTION: Vous utilisez le mot de passe par défaut 'admin'.\n"
                            "   Pour des raisons de sécurité, changez-le dès que possible !\n"
                            "   Commande: python manage.py init_superuser --update-password --password nouveaumotdepasse"
                        )
                    )

        except ValidationError as e:
            raise CommandError(f"Erreur de validation: {e}")

        except Exception as e:
            logger.error(f"Erreur lors de la création du superuser: {e}")
            raise CommandError(f"Erreur inattendue: {e}")

    def validate_inputs(self, email, username, password):
        """Valide les paramètres d'entrée."""
        errors = []

        if not email or "@" not in email:
            errors.append("L'email doit être une adresse email valide")

        if not username or len(username) < 3:
            errors.append("Le nom d'utilisateur doit contenir au moins 3 caractères")

        if not password or len(password) < 4:
            errors.append("Le mot de passe doit contenir au moins 4 caractères")

        if errors:
            raise CommandError(
                "Erreurs de validation:\n"
                + "\n".join(f"  - {error}" for error in errors)
            )
