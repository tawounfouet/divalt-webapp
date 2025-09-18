# Configuration personnalisée de l'administration Django
# Ce fichier configure les titres et la personnalisation de l'interface d'administration Divalt

from django.contrib import admin
from django.contrib.admin import AdminSite
from django.utils.html import format_html

# Configuration des titres de l'admin
# admin.site.site_header = "🏠 Administration Divalt"
# admin.site.site_title = "Divalt Admin"
# admin.site.index_title = "Tableau de bord - Gestion des données"

# Personnalisation supplémentaire
admin.site.site_url = "/"  # Lien vers le site principal
admin.site.enable_nav_sidebar = True  # Activer la sidebar de navigation


# Customisation du template de base (optionnel)
class DivaltAdminSite(AdminSite):
    """Site d'administration personnalisé pour Divalt."""

    site_header = "🏠 Administration Divalt"
    site_title = "Divalt Admin"
    index_title = "Tableau de bord - Gestion des données"

    def each_context(self, request):
        """Ajout de contexte personnalisé."""
        context = super().each_context(request)
        context.update(
            {
                "subtitle": "Plateforme de gestion des adhérents",
                "version": "1.0.0",
            }
        )
        return context


# Optionnel : Utilisation du site personnalisé
# admin_site = DivaltAdminSite(name='divalt_admin')ration personnalisée de l'administration Django
# Ce fichier configure uniquement les couleurs avec le design system Divalt

from django.contrib import admin

# Configuration des titres de l'admin
admin.site.site_header = "Administration Divalt"
admin.site.site_title = "Divalt Admin"
admin.site.index_title = "Tableau de bord"
