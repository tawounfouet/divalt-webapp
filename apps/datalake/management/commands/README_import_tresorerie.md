# Import du Journal de Trésorerie

## 📋 Description

Commande Django pour importer le journal de trésorerie (suivi des adhésions et données financières) depuis un fichier CSV ou Excel.

## 🚀 Usage

```bash
python manage.py import_tresorerie_journal <path_to_file> [options]
```

### Options disponibles

- `--clear` : Supprimer toutes les entrées existantes avant l'import
- `--dry-run` : Simuler l'import sans sauvegarder dans la base de données

## 📝 Exemples

### Import normal
```bash
python manage.py import_tresorerie_journal apps/datalake/data/export-journal_09-10-2025.csv
```

### Import avec suppression des données existantes
```bash
python manage.py import_tresorerie_journal apps/datalake/data/export-journal_09-10-2025.csv --clear
```

### Simulation (dry-run)
```bash
python manage.py import_tresorerie_journal apps/datalake/data/export-journal_09-10-2025.csv --dry-run
```

## 📄 Format du fichier

### CSV (recommandé)
- **Délimiteur** : `;` (point-virgule)
- **Encodage** : UTF-8 avec BOM (`utf-8-sig`)
- **En-tête** : Ligne 1

### Excel
- Format `.xlsx`
- Données dans la première feuille
- En-tête en ligne 1

## 🗂️ Structure des colonnes

| Index | Colonne | Champ modèle | Type | Obligatoire |
|-------|---------|--------------|------|-------------|
| 0 | Nom | `nom` | Texte | ✅ Oui |
| 1 | Prénom | `prenom` | Texte | Non |
| 2 | Statut | `statut` | Code (AC/IN/DE/SU/AT/NV) | Non |
| 3 | Commentaires | `commentaires` | Texte long | Non |
| 4 | Année 1ère adhésion | `annee_premiere_adhesion` | Nombre | Non |
| 5 | Année Démission | `annee_demission` | Nombre | Non |
| 6-7 | # (vides) | - | - | - |
| 8 | Tel | `telephone` | Texte | Non |
| 9 | email | `email` | Email | Non |
| 10 | ID de l'objet MTSF | `id_objet_microsoft` | UUID | Non |
| 11 | Nom (MS) | `nom_microsoft` | Texte | Non |
| 12 | Prénom (MS) | `prenom_microsoft` | Texte | Non |
| 13 | Email Divalt | `email_divalt` | Email | Non (clé unique) |
| 14 | ID DIVALT | `id_divalt` | Texte | Non (clé unique) |
| 15 | #1 ID_année | `id_annee` | Texte | Non |
| 16 | # ID_rang | `id_rang` | Texte | Non |
| 17 | # ID_rang2 | `id_rang2` | Texte | Non |
| 18 | #2 ID_Trigram | `id_trigram` | Texte | Non |

## 🔑 Codes Statut

| Code | Signification |
|------|--------------|
| `AC` | Actif |
| `IN` | Inactif |
| `DE` | Démission |
| `SU` | Suspendu |
| `AT` | En attente |
| `NV` | Nouveau |

## 🔄 Gestion des doublons

La commande détecte les doublons basés sur le champ **`email_divalt`** :
- Si un email Divalt existe déjà → **mise à jour** de l'entrée existante
- Sinon → **création** d'une nouvelle entrée

## 🆔 Génération automatique des IDs

La commande génère automatiquement certains identifiants s'ils sont manquants :

### ID Trigram
Format : `{1ère lettre prénom}{2 premières lettres nom}`
- Exemple : Cindy ATIOZANG → `CAT`

### ID Année
Format : `{année sur 2 chiffres}`
- Exemple : 2016 → `16`

### ID Divalt
Format : `DA{année}-{rang:003}-{trigram}`
- Exemple : `DA16-002-CAT`
- **Requis** : `annee_premiere_adhesion`, `id_rang`, `id_trigram`

## 📊 Rapport d'importation

Après chaque import, un rapport détaillé est affiché :

```
======================================================================
RAPPORT D'IMPORTATION
======================================================================
📁 Fichier source    : export-journal_09-10-2025.csv
📊 Lignes traitées   : 94
⚪ Lignes vides      : 0
✓ Importées          : 93
⟳ Doublons (màj)     : 1
✗ Erreurs            : 0

======================================================================
STATISTIQUES
======================================================================
📊 Total entrées     : 93
✓ Actifs (AC)        : 0
⏸ Inactifs (IN)      : 93
✗ Démissions (DE)    : 0
📧 Avec email Divalt : 93
🔗 Avec ID Microsoft : 92

======================================================================
✓ Importation terminée
======================================================================
```

## 🔗 Réconciliation avec Microsoft

Le champ `id_objet_microsoft` permet de lier les entrées trésorerie avec les comptes Microsoft 365 importés via `import_microsoft_users`.

**Champs de réconciliation** :
- `email_divalt` ↔️ `nom_principal_utilisateur` (Microsoft)
- `id_objet_microsoft` ↔️ `id_de_lobjet` (Microsoft)

## ⚠️ Données réelles importées (09/10/2025)

- **Fichier** : `export-journal_09-10-2025.csv`
- **Total** : 93 adhérents
- **Période** : 2016-2025
- **Statut** : 100% Inactifs (IN)
- **Couverture Microsoft** : 92/93 (98.9%)

## 🐛 Dépannage

### Erreur "No module named 'openpyxl'"
Pour importer des fichiers Excel (`.xlsx`), installez openpyxl :
```bash
pip install openpyxl
```

### Erreur de délimiteur CSV
Assurez-vous que le CSV utilise `;` comme délimiteur, pas `,`.

### Erreur d'encodage
Le fichier doit être encodé en UTF-8 (avec ou sans BOM). La commande gère automatiquement le BOM.

### Doublons non détectés
Vérifiez que le champ `email_divalt` est correctement rempli et unique.

## 📚 Voir aussi

- [README_import_microsoft.md](./README_import_microsoft.md) - Import des utilisateurs Microsoft 365
- [README_import_helloasso.md](./README_import_helloasso.md) - Import des paiements HelloAsso
