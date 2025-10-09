# Commande d'importation des utilisateurs Microsoft

## Description

Cette commande permet d'importer les données des utilisateurs Microsoft 365/Entra ID depuis un fichier CSV exporté depuis le portail Microsoft.

## Utilisation

### Import simple
```bash
python manage.py import_microsoft_users backend/apps/datalake/data/microsoft-users_08_10_2025\ 23_44_02.csv
```

### Suppression des données existantes puis import
```bash
python manage.py import_microsoft_users --clear backend/apps/datalake/data/microsoft-users_08_10_2025\ 23_44_02.csv
```

### Mode mise à jour (update or create basé sur id_objet)
```bash
python manage.py import_microsoft_users --update backend/apps/datalake/data/microsoft-users_08_10_2025\ 23_44_02.csv
```

## Format du fichier CSV

Le fichier CSV doit contenir les colonnes suivantes (exportées depuis Microsoft 365) :

- Display name
- DirSyncEnabled
- User principal name
- Object Id
- First name
- Last name
- When created
- Soft deletion time stamp
- Title
- Department
- Preferred data location
- City
- CountryOrRegion
- Office
- StateOrProvince
- Usage location
- Last dirsync time
- Block credential
- Licenses
- Password never expires
- Last password change time stamp
- Mobile Phone
- Phone number
- Postal code
- Preferred language
- Street address
- Fax
- Proxy addresses

## Options

- `csv_file` : Chemin vers le fichier CSV à importer (obligatoire)
- `--clear` : Supprime toutes les données existantes avant l'import
- `--update` : Met à jour les enregistrements existants basés sur `id_objet` (Object Id)

## Fonctionnalités

✅ **Validation des données**
- Vérification de l'existence du fichier
- Vérification du format CSV
- Parsing des dates au format ISO (YYYY-MM-DD HH:MM:SSZ)
- Conversion des booléens (True/False)

✅ **Gestion des erreurs**
- Transactions atomiques par ligne
- Rapport détaillé des erreurs
- Affichage des 10 premières erreurs

✅ **Traçabilité**
- Enregistrement du fichier source
- Enregistrement du numéro de ligne source
- Statut de traitement (en_attente par défaut)

✅ **Mode mise à jour**
- Évite les doublons basés sur `id_objet`
- Update or Create automatique

## Exemples de sortie

### Succès complet
```
Importation depuis microsoft-users_08_10_2025 23_44_02.csv...
======================================================================
✅ Enregistrements créés: 150
✨ Aucune erreur
======================================================================

✅ Import terminé avec succès: 150 utilisateurs importés
```

### Avec mise à jour
```
Importation depuis microsoft-users_08_10_2025 23_44_02.csv...
======================================================================
✅ Enregistrements créés: 20
🔄 Enregistrements mis à jour: 130
✨ Aucune erreur
======================================================================

✅ Import terminé avec succès: 150 utilisateurs importés
```

### Avec erreurs
```
Importation depuis microsoft-users_08_10_2025 23_44_02.csv...
  ❌ Ligne 5: user@example.org - id_objet: This field is required
  ❌ Ligne 12: test@example.org - Duplicate entry for id_objet

======================================================================
✅ Enregistrements créés: 148
❌ Erreurs: 2
======================================================================

📋 Détail des erreurs:
  • Ligne 5: user@example.org - id_objet: This field is required
  • Ligne 12: test@example.org - Duplicate entry for id_objet

✅ Import terminé avec succès: 148 utilisateurs importés
```

## Après l'import

Les données importées auront le statut `en_attente` par défaut. Vous pouvez ensuite :

1. Traiter les imports avec une autre commande de management
2. Visualiser les données dans l'admin Django
3. Créer des rapports de réconciliation

## Modèle de données

Voir : `backend/apps/datalake/models/microsoft_import.py`

Le modèle `MicrosoftImport` contient :
- Tous les champs du CSV
- Métadonnées d'importation (date_importation, fichier_source, ligne_source)
- Statut de traitement (en_attente, traite, erreur)
- Notes d'erreur pour le débogage
