"""
Administration modulaire pour l'application datalake.

Ce module importe et enregistre automatiquement tous les admins.
Pour ajouter un nouveau modèle à l'admin:

1. Créer un fichier dans admin/ (ex: mon_modele.py)
2. Définir la classe admin avec @admin.register(MonModele)
3. L'importer ici

Les admins sont organisés par modèle pour faciliter la maintenance.
"""

# Imports des admins spécifiques
# L'enregistrement se fait via le décorateur @admin.register dans chaque fichier
from . import microsoft_import  # noqa: F401
from . import helloasso_payment  # noqa: F401
from . import tresorerie_journal  # noqa: F401

# TODO: Migrer les anciens admins
# from . import formulaire_import
# from . import helloasso_import


# Exports pour usage externe
__all__ = [
    "microsoft_import",
    "helloasso_payment",
    "tresorerie_journal",
]
