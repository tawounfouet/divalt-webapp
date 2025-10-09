# Commande d'importation des paiements HelloAsso

## Description

Cette commande permet d'importer les données de paiement HelloAsso depuis un fichier CSV exporté depuis la plateforme HelloAsso.

## Format du fichier CSV

Le fichier CSV doit être l'export standard de HelloAsso avec les colonnes suivantes (séparateur: point-virgule `;`):

- Référence commande
- Référence paiement
- Montant total
- Date du paiement
- Statut du paiement
- Versé
- Date du versement
- Nom payeur
- Prénom payeur
- Email payeur
- Date de naissance
- Raison sociale
- SIREN
- Forme juridique
- Campagne
- Type de campagne
- Type
- Montant du tarif
- Montant des options
- Don supplémentaire
- Code Promo
- Montant du code promo
- Moyen de paiement
- Attestation
- Reçu fiscal
- Numéro de reçu
- Adresse payeur
- Code Postal payeur
- Ville payeur
- Pays payeur
- Commentaire

## Utilisation

### Import simple
```bash
python manage.py import_helloasso_payments backend/apps/datalake/data/export-helloasso_2019-09_10_2025.csv
```

### Suppression des données existantes puis import
```bash
python manage.py import_helloasso_payments --clear backend/apps/datalake/data/export-helloasso_2019-09_10_2025.csv
```

### Mode mise à jour (update or create basé sur reference_paiement)
```bash
python manage.py import_helloasso_payments --update backend/apps/datalake/data/export-helloasso_2019-09_10_2025.csv
```

## Options

- `csv_file` : Chemin vers le fichier CSV à importer (obligatoire)
- `--clear` : Supprime toutes les données existantes avant l'import
- `--update` : Met à jour les enregistrements existants basés sur `reference_paiement` (Référence paiement)

## Fonctionnalités

✅ **Validation des données**
- Vérification de l'existence du fichier
- Vérification du format CSV
- Parsing des dates au format français (DD/MM/YYYY HH:MM:SS)
- Parsing des montants au format français (virgule comme séparateur décimal)
- Conversion des booléens (Oui/Non)
- Support de l'encodage UTF-8 avec BOM

✅ **Gestion des erreurs**
- Transactions atomiques par ligne
- Rapport détaillé des erreurs
- Affichage des 10 premières erreurs

✅ **Traçabilité**
- Enregistrement du fichier source
- Enregistrement du numéro de ligne source
- Statut de traitement (en_attente par défaut)

✅ **Mode mise à jour**
- Évite les doublons basés sur `reference_paiement`
- Update or Create automatique

## Mapping des colonnes

| Colonne CSV | Champ modèle | Type | Notes |
|-------------|--------------|------|-------|
| Référence commande | `reference_commande` | string | Numéro de commande HelloAsso |
| Référence paiement | `reference_paiement` | string | **Clé unique** |
| Montant total | `montant_total` | decimal | Format: `30,00` → `30.00` |
| Date du paiement | `date_paiement` | datetime | Format: `25/09/2025 09:00:23` |
| Statut du paiement | `statut_paiement` | choice | Payé, Remboursé, Annulé, etc. |
| Versé | `verse` | boolean | Oui/Non |
| Date du versement | `date_versement` | date | Format: `09/09/2025` |
| Nom payeur | `nom_payeur` | string | |
| Prénom payeur | `prenom_payeur` | string | |
| Email payeur | `email_payeur` | email | **Clé de réconciliation** |
| Date de naissance | `date_naissance` | date | |
| Raison sociale | `raison_sociale` | string | Si paiement entreprise |
| SIREN | `siren` | string | |
| Forme juridique | `forme_juridique` | string | |
| Campagne | `campagne` | string | Nom de la campagne |
| Type de campagne | `type_campagne` | choice | Adhésion, Don, Billetterie, etc. |
| Type | `type_paiement` | choice | Paiement unique, récurrent |
| Montant du tarif | `montant_tarif` | decimal | |
| Montant des options | `montant_options` | decimal | |
| Don supplémentaire | `don_supplementaire` | decimal | |
| Code Promo | `code_promo` | string | |
| Montant du code promo | `montant_code_promo` | decimal | |
| Moyen de paiement | `moyen_paiement` | choice | Carte bancaire, Virement, etc. |
| Attestation | `url_attestation` | url | URL vers l'attestation |
| Reçu fiscal | `recu_fiscal` | string | Oui/Non |
| Numéro de reçu | `numero_recu` | string | |
| Adresse payeur | `adresse_payeur` | text | |
| Code Postal payeur | `code_postal_payeur` | string | |
| Ville payeur | `ville_payeur` | string | |
| Pays payeur | `pays_payeur` | string | |
| Commentaire | `commentaire` | text | |

## Exemples de sortie

### Succès complet
```
Importation depuis export-helloasso_2019-09_10_2025.csv...
======================================================================
✅ Enregistrements créés: 150
✨ Aucune erreur
======================================================================

✅ Import terminé avec succès: 150 paiements importés
```

### Avec mise à jour
```
Importation depuis export-helloasso_2019-09_10_2025.csv...
======================================================================
✅ Enregistrements créés: 20
🔄 Enregistrements mis à jour: 130
✨ Aucune erreur
======================================================================

✅ Import terminé avec succès: 150 paiements importés
```

### Avec erreurs
```
Importation depuis export-helloasso_2019-09_10_2025.csv...
  ❌ Ligne 5: 12345678 - reference_paiement: This field cannot be blank
  ❌ Ligne 12: 87654321 - Duplicate entry for reference_paiement

======================================================================
✅ Enregistrements créés: 148
❌ Erreurs: 2
======================================================================

📋 Détail des erreurs:
  • Ligne 5: 12345678 - reference_paiement: This field cannot be blank
  • Ligne 12: 87654321 - Duplicate entry for reference_paiement

✅ Import terminé avec succès: 148 paiements importés
```

## Après l'import

Les données importées auront le statut `en_attente` par défaut. Vous pouvez ensuite :

1. Traiter les imports avec une autre commande de management
2. Visualiser les données dans l'admin Django
3. Créer des rapports de réconciliation avec les données du formulaire d'adhésion

## Modèle de données

Voir : `backend/apps/datalake/models/helloasso_payment.py`

Le modèle `HelloAssoPayment` contient :
- Tous les champs du CSV d'export HelloAsso
- Métadonnées d'importation (date_importation, fichier_source, ligne_source)
- Statut de traitement (en_attente, traite, erreur)
- Notes d'erreur pour le débogage
- Properties utiles (`paiement_valide`, `paiement_verse`, `nom_complet_payeur`, etc.)

## Différence avec HelloAssoImport

- **`HelloAssoPayment`** : Données de transaction (export CSV HelloAsso) - **CE MODÈLE**
- **`HelloAssoImport`** : Données du formulaire d'adhésion (à importer via API ou autre export)

Les deux modèles peuvent être réconciliés via :
- `email_payeur` (HelloAssoPayment) ↔ `adresse_de_messagerie` (HelloAssoImport)
- `reference_paiement` (clé commune)
