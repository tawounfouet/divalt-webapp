"""
Commande Django pour importer le journal de trésorerie depuis un fichier CSV ou Excel.

Usage:
    python manage.py import_tresorerie_journal <path_to_file>

Exemples:
    python manage.py import_tresorerie_journal apps/datalake/data/export-journal_09-10-2025.csv
    python manage.py import_tresorerie_journal apps/datalake/data/journal_tresorerie.xlsx

Description:
    Import automatique du journal de trésorerie depuis un fichier CSV (délimiteur ;) ou Excel avec:
    - Mapping intelligent des colonnes
    - Génération automatique des IDs (trigramme, année, Divalt)
    - Validation des données
    - Gestion des doublons
    - Reporting détaillé
"""

import csv
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from apps.datalake.models import TresorerieJournal

# openpyxl est optionnel (seulement pour les fichiers Excel)
try:
    import openpyxl

    HAS_OPENPYXL = True
except ImportError:
    HAS_OPENPYXL = False


class Command(BaseCommand):
    help = "Importe le journal de trésorerie depuis un fichier Excel"

    def add_arguments(self, parser):
        parser.add_argument(
            "file_path", type=str, help="Chemin vers le fichier Excel à importer"
        )
        parser.add_argument(
            "--clear",
            action="store_true",
            help="Supprimer toutes les entrées existantes avant l'import",
        )
        parser.add_argument(
            "--dry-run",
            action="store_true",
            help="Simuler l'import sans sauvegarder dans la base de données",
        )

    def handle(self, *args, **options):
        file_path = options["file_path"]
        clear_existing = options.get("clear", False)
        dry_run = options.get("dry_run", False)

        self.stdout.write(self.style.SUCCESS(f"\n{'='*70}"))
        self.stdout.write(self.style.SUCCESS("IMPORT DU JOURNAL DE TRÉSORERIE"))
        self.stdout.write(self.style.SUCCESS(f"{'='*70}\n"))

        if dry_run:
            self.stdout.write(
                self.style.WARNING(
                    "⚠️  MODE DRY-RUN - Aucune donnée ne sera sauvegardée\n"
                )
            )

        # Vérifier l'existence du fichier
        import os

        if not os.path.exists(file_path):
            raise CommandError(f"Le fichier {file_path} n'existe pas")

        # Supprimer les entrées existantes si demandé
        if clear_existing and not dry_run:
            count = TresorerieJournal.objects.count()
            TresorerieJournal.objects.all().delete()
            self.stdout.write(
                self.style.WARNING(f"✓ {count} entrées existantes supprimées")
            )

        # Déterminer le type de fichier (CSV ou Excel)
        is_csv = file_path.lower().endswith(".csv")

        # Lire le fichier selon son type
        if is_csv:
            # Lire le CSV avec délimiteur point-virgule et encoding UTF-8 avec BOM
            try:
                with open(file_path, "r", encoding="utf-8-sig") as csvfile:
                    reader = csv.reader(csvfile, delimiter=";")
                    rows = list(reader)
                    self.stdout.write(
                        self.style.SUCCESS(
                            f"✓ Fichier CSV chargé: {os.path.basename(file_path)}"
                        )
                    )
            except Exception as e:
                raise CommandError(f"Erreur lors de la lecture du fichier CSV: {e}")
        else:
            # Lire le fichier Excel
            if not HAS_OPENPYXL:
                raise CommandError(
                    "Le module 'openpyxl' n'est pas installé. "
                    "Installez-le avec: pip install openpyxl"
                )
            try:
                workbook = openpyxl.load_workbook(file_path, data_only=True)
                sheet = workbook.active
                rows = list(sheet.iter_rows(values_only=True))
                self.stdout.write(
                    self.style.SUCCESS(
                        f"✓ Fichier Excel chargé: {os.path.basename(file_path)}"
                    )
                )
            except Exception as e:
                raise CommandError(f"Erreur lors de la lecture du fichier Excel: {e}")

        # Header (première ligne)
        if not rows:
            raise CommandError("Le fichier est vide")

        # Mapping des colonnes (basé sur les données réelles du CSV)
        # Index des colonnes (0-based):
        # 0: Nom, 1: Prénom, 2: Statut, 3: Commentaires, 4: Année 1ère adhésion,
        # 5: Année démission, 6: # (vide), 7: # (vide), 8: Tel, 9: email,
        # 10: ID de l'objet MTSF, 11: Nom (MS), 12: Prénom (MS), 13: Email Divalt,
        # 14: ID DIVALT, 15: #1 ID_année, 16: # ID_rang, 17: # ID_rang2, 18: #2 ID_Trigram

        column_indices = {
            "nom": 0,
            "prenom": 1,
            "statut": 2,
            "commentaires": 3,
            "annee_premiere_adhesion": 4,
            "annee_demission": 5,
            # 6 et 7 sont vides (#)
            "telephone": 8,
            "email": 9,
            "id_objet_microsoft": 10,
            "nom_microsoft": 11,
            "prenom_microsoft": 12,
            "email_divalt": 13,
            "id_divalt": 14,
            "id_annee": 15,
            "id_rang": 16,
            "id_rang2": 17,
            "id_trigram": 18,
        }

        # Statistiques
        stats = {
            "total": 0,
            "success": 0,
            "duplicates": 0,
            "errors": 0,
            "empty_rows": 0,
        }
        errors = []

        # Traiter les lignes (skip header row 1)
        self.stdout.write("\n📊 Traitement des lignes...\n")

        for row_num, row in enumerate(rows[1:], start=2):  # Skip header (index 0)
            stats["total"] += 1

            # Ignorer les lignes vides
            if not any(row):
                stats["empty_rows"] += 1
                continue

            # Extraire les données selon le mapping par index
            data = {}
            for field_name, col_index in column_indices.items():
                value = row[col_index] if col_index < len(row) else None

                # Nettoyer et formater les valeurs
                if value is not None:
                    if isinstance(value, str):
                        value = value.strip()
                        # Convertir les chaînes vides en None pour les champs optionnels
                        if value == "":
                            value = None

                data[field_name] = value

            # Convertir None en chaîne vide pour les champs texte obligatoires (défaut Django)
            text_fields = [
                "commentaires",
                "email",
                "telephone",
                "nom_microsoft",
                "prenom_microsoft",
                "email_divalt",
                "id_divalt",
                "id_annee",
                "id_rang",
                "id_rang2",
                "id_trigram",
                "id_objet_microsoft",
            ]
            for field in text_fields:
                if data.get(field) is None:
                    data[field] = ""

            # Validation minimale
            if not data.get("nom"):
                stats["empty_rows"] += 1
                continue

            # Afficher les premières entrées pour debug
            if stats["success"] + stats["errors"] < 3:
                self.stdout.write(
                    f"  Ligne {row_num}: {data.get('prenom', '')} {data.get('nom', '')} "
                    f"({data.get('statut', 'N/A')})"
                )

            try:
                with transaction.atomic():
                    # Vérifier les doublons sur email_divalt (s'il existe)
                    if data.get("email_divalt"):
                        existing = TresorerieJournal.objects.filter(
                            email_divalt=data["email_divalt"]
                        ).first()

                        if existing:
                            stats["duplicates"] += 1
                            if not dry_run:
                                # Mettre à jour l'entrée existante
                                for key, value in data.items():
                                    setattr(existing, key, value)
                                existing.fichier_source = os.path.basename(file_path)
                                existing.ligne_source = row_num
                                existing.save()
                            continue

                    # Créer une nouvelle entrée
                    if not dry_run:
                        entry = TresorerieJournal(**data)
                        entry.fichier_source = os.path.basename(file_path)
                        entry.ligne_source = row_num

                        # Générer les IDs manquants automatiquement
                        if not entry.id_trigram:
                            entry.id_trigram = entry.generer_id_trigram()

                        if not entry.id_annee and entry.annee_premiere_adhesion:
                            entry.id_annee = entry.generer_id_annee()

                        # Générer l'ID Divalt si tous les composants sont présents
                        if not entry.id_divalt and entry.id_rang:
                            entry.id_divalt = entry.generer_id_divalt()

                        entry.save()

                    stats["success"] += 1

            except Exception as e:
                stats["errors"] += 1
                error_msg = f"Ligne {row_num}: {str(e)}"
                errors.append(error_msg)

                if stats["errors"] <= 5:  # Afficher les 5 premières erreurs
                    self.stdout.write(self.style.ERROR(f"  ✗ {error_msg}"))

        # Rapport final
        self.stdout.write(f"\n{'='*70}")
        self.stdout.write(self.style.SUCCESS("RAPPORT D'IMPORTATION"))
        self.stdout.write(f"{'='*70}\n")

        self.stdout.write(f"📁 Fichier source    : {os.path.basename(file_path)}")
        self.stdout.write(f"📊 Lignes traitées   : {stats['total']}")
        self.stdout.write(f"⚪ Lignes vides      : {stats['empty_rows']}")
        self.stdout.write(
            self.style.SUCCESS(f"✓ Importées          : {stats['success']}")
        )
        self.stdout.write(
            self.style.WARNING(f"⟳ Doublons (màj)     : {stats['duplicates']}")
        )
        self.stdout.write(self.style.ERROR(f"✗ Erreurs            : {stats['errors']}"))

        if dry_run:
            self.stdout.write(
                self.style.WARNING(f"\n⚠️  DRY-RUN: Aucune donnée n'a été sauvegardée")
            )

        if stats["errors"] > 5:
            self.stdout.write(
                self.style.ERROR(
                    f"\n⚠️  {stats['errors'] - 5} erreurs supplémentaires non affichées"
                )
            )

        # Afficher quelques statistiques sur les données importées
        if not dry_run and stats["success"] > 0:
            self.stdout.write(f"\n{'='*70}")
            self.stdout.write("STATISTIQUES")
            self.stdout.write(f"{'='*70}\n")

            total_entries = TresorerieJournal.objects.count()
            actifs = TresorerieJournal.objects.filter(statut="AC").count()
            inactifs = TresorerieJournal.objects.filter(statut="IN").count()
            demissions = TresorerieJournal.objects.filter(statut="DE").count()
            avec_email_divalt = TresorerieJournal.objects.exclude(
                email_divalt=""
            ).count()
            avec_ms_id = TresorerieJournal.objects.exclude(
                id_objet_microsoft=""
            ).count()

            self.stdout.write(f"📊 Total entrées     : {total_entries}")
            self.stdout.write(f"✓ Actifs (AC)        : {actifs}")
            self.stdout.write(f"⏸ Inactifs (IN)      : {inactifs}")
            self.stdout.write(f"✗ Démissions (DE)    : {demissions}")
            self.stdout.write(f"📧 Avec email Divalt : {avec_email_divalt}")
            self.stdout.write(f"🔗 Avec ID Microsoft : {avec_ms_id}")

        self.stdout.write(f"\n{'='*70}")
        self.stdout.write(self.style.SUCCESS("✓ Importation terminée"))
        self.stdout.write(f"{'='*70}\n")
