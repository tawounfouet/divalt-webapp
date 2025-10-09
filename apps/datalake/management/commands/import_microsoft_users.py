"""
Commande de management Django pour importer les utilisateurs Microsoft depuis un fichier CSV.

Usage:
    python manage.py import_microsoft_users <chemin_csv>
    python manage.py import_microsoft_users --clear <chemin_csv>
    python manage.py import_microsoft_users --update <chemin_csv>
"""

import csv
from datetime import datetime
from pathlib import Path

from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.utils import timezone

from apps.datalake.models import MicrosoftImport


class Command(BaseCommand):
    help = "Importe les utilisateurs Microsoft depuis un fichier CSV"

    def add_arguments(self, parser):
        parser.add_argument(
            "csv_file",
            type=str,
            help="Chemin vers le fichier CSV à importer",
        )
        parser.add_argument(
            "--clear",
            action="store_true",
            help="Supprime toutes les données existantes avant l'import",
        )
        parser.add_argument(
            "--update",
            action="store_true",
            help="Met à jour les enregistrements existants basés sur id_objet",
        )

    def handle(self, *args, **options):
        csv_file = options["csv_file"]
        clear = options["clear"]
        update_mode = options["update"]

        # Vérification du fichier
        file_path = Path(csv_file)
        if not file_path.exists():
            raise CommandError(f"Le fichier '{csv_file}' n'existe pas")

        if not file_path.suffix.lower() == ".csv":
            raise CommandError(f"Le fichier doit être au format CSV")

        # Suppression des données existantes si demandé
        if clear:
            count = MicrosoftImport.objects.count()
            if count > 0:
                self.stdout.write(
                    self.style.WARNING(
                        f"Suppression de {count} enregistrements existants..."
                    )
                )
                MicrosoftImport.objects.all().delete()

        # Import des données
        self.stdout.write(f"Importation depuis {file_path.name}...")

        created_count = 0
        updated_count = 0
        error_count = 0
        errors = []

        try:
            with open(file_path, "r", encoding="utf-8-sig") as csvfile:
                reader = csv.DictReader(csvfile)

                for line_number, row in enumerate(
                    reader, start=2
                ):  # Start at 2 (header is 1)
                    try:
                        with transaction.atomic():
                            data = self._parse_row(
                                row, str(file_path.name), line_number
                            )

                            if update_mode and data.get("id_objet"):
                                obj, created = MicrosoftImport.objects.update_or_create(
                                    id_objet=data["id_objet"],
                                    defaults=data,
                                )
                                if created:
                                    created_count += 1
                                else:
                                    updated_count += 1
                            else:
                                MicrosoftImport.objects.create(**data)
                                created_count += 1

                    except Exception as e:
                        error_count += 1
                        upn = row.get("User principal name", "N/A")
                        error_msg = f"Ligne {line_number}: {upn} - {str(e)}"
                        errors.append(error_msg)
                        self.stdout.write(self.style.ERROR(f"  ❌ {error_msg}"))

        except Exception as e:
            raise CommandError(f"Erreur lors de la lecture du fichier: {str(e)}")

        # Résumé
        self.stdout.write("\n" + "=" * 70)
        self.stdout.write(
            self.style.SUCCESS(f"✅ Enregistrements créés: {created_count}")
        )
        if update_mode:
            self.stdout.write(
                self.style.SUCCESS(f"🔄 Enregistrements mis à jour: {updated_count}")
            )
        if error_count > 0:
            self.stdout.write(self.style.ERROR(f"❌ Erreurs: {error_count}"))
        else:
            self.stdout.write(self.style.SUCCESS("✨ Aucune erreur"))
        self.stdout.write("=" * 70)

        if errors:
            self.stdout.write("\n📋 Détail des erreurs:")
            for error in errors[:10]:  # Limiter à 10 premières erreurs
                self.stdout.write(f"  • {error}")
            if len(errors) > 10:
                self.stdout.write(
                    self.style.WARNING(
                        f"\n  ⚠️  ... et {len(errors) - 10} autres erreurs"
                    )
                )

        # Message de succès final
        total = created_count + updated_count
        if total > 0:
            self.stdout.write(
                self.style.SUCCESS(
                    f"\n✅ Import terminé avec succès: {total} utilisateurs importés"
                )
            )

    def _parse_row(self, row: dict, fichier_source: str, ligne_source: int) -> dict:
        """Parse une ligne CSV et retourne un dictionnaire pour créer un MicrosoftImport."""

        def parse_datetime(value: str) -> datetime | None:
            """Parse une date au format ISO avec timezone."""
            if not value or value.strip() == "":
                return None
            try:
                # Format: 2024-09-20 17:24:46Z
                dt = datetime.strptime(value.strip(), "%Y-%m-%d %H:%M:%SZ")
                return timezone.make_aware(dt, timezone.utc)
            except ValueError:
                return None

        def parse_bool(value: str) -> bool:
            """Parse un booléen."""
            if not value:
                return False
            return value.strip().lower() in ("true", "1", "yes", "oui")

        return {
            # Identifiants et informations de base
            "nom_complet": row.get("Display name", "").strip(),
            "dir_sync_enabled": parse_bool(row.get("DirSyncEnabled", "")),
            "nom_utilisateur_principal": row.get("User principal name", "").strip(),
            "id_objet": row.get("Object Id", "").strip(),
            "prenom": row.get("First name", "").strip(),
            "nom": row.get("Last name", "").strip(),
            # Informations temporelles
            "date_creation": parse_datetime(row.get("When created", "")),
            "horodatage_suppression_reversible": parse_datetime(
                row.get("Soft deletion time stamp", "")
            ),
            "heure_derniere_synchronisation_annuaire": parse_datetime(
                row.get("Last dirsync time", "")
            ),
            "horodatage_dernier_changement_mot_passe": parse_datetime(
                row.get("Last password change time stamp", "")
            ),
            # Informations organisationnelles
            "titre": row.get("Title", "").strip(),
            "service": row.get("Department", "").strip(),
            "position_defaut_donnees": row.get("Preferred data location", "").strip(),
            "lieu_utilisation": row.get("Usage location", "").strip(),
            # Informations géographiques
            "ville": row.get("City", "").strip(),
            "country_or_region": row.get("CountryOrRegion", "").strip(),
            "bureau": row.get("Office", "").strip(),
            "state_or_province": row.get("StateOrProvince", "").strip(),
            "code_postal": row.get("Postal code", "").strip(),
            "adresse_postale": row.get("Street address", "").strip(),
            # Informations de contact
            "telephone_mobile": row.get("Mobile Phone", "").strip(),
            "numero_telephone": row.get("Phone number", "").strip(),
            "telecopie": row.get("Fax", "").strip(),
            "adresses_proxy": row.get("Proxy addresses", "").strip(),
            # Paramètres de sécurité et compte
            "bloquer_informations_identification": parse_bool(
                row.get("Block credential", "")
            ),
            "mot_passe_expire_jamais": parse_bool(
                row.get("Password never expires", "")
            ),
            # Licences et paramètres
            "licences": row.get("Licenses", "").strip(),
            "langue_par_defaut": row.get("Preferred language", "").strip(),
            # Métadonnées d'importation
            "fichier_source": fichier_source,
            "ligne_source": ligne_source,
            "statut_traitement": "en_attente",
        }
