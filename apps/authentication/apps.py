from django.apps import AppConfig


class AuthenticationConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "apps.authentication"
    verbose_name = "1. Gestion des utilisateurs"

    def ready(self):
        """Importer les signaux quand l'application est prête."""
        import apps.authentication.signals
