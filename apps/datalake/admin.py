"""
Point d'entrée pour l'administration Django de l'application datalake.

Ce fichier importe les admins modulaires depuis le package admin/.
Pour ajouter un nouveau modèle à l'admin, créer un fichier dans admin/
et l'importer dans admin/__init__.py

Structure:
    admin/
        ├── __init__.py          # Enregistrements et exports
        ├── base.py              # Classes de base et filtres
        ├── microsoft_import.py  # Admin Microsoft
        ├── helloasso_payment.py # Admin HelloAsso Payment
        └── tresorerie_journal.py # Admin Trésorerie

Les anciens admins (FormulaireImport, HelloAssoImport) sont dans admin_legacy.py.bak
et doivent être migrés vers le nouveau format modulaire.
"""

# Import des admins modulaires
# Les admins sont déjà enregistrés via @admin.register dans leur fichier respectif
# Cet import déclenche l'enregistrement automatique
from .admin import (  # noqa: F401
    MicrosoftImportAdmin,
    HelloAssoPaymentAdmin,
    TresorerieJournalAdmin,
)

# Export des classes de base pour usage externe si besoin
from .admin import (  # noqa: F401
    BaseImportAdmin,
    StatutTraitementFilter,
    DateImportationFilter,
    STATUT_COLORS,
    PAIEMENT_COLORS,
    ADHERENT_STATUT_COLORS,
)
