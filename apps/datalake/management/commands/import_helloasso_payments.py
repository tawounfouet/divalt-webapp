"""
Commande de management Django pour importer les paiements HelloAsso depuis un fichier CSV.

Usage:
    python manage.py import_helloasso_payments <chemin_csv>
    python manage.py import_helloasso_payments --clear <chemin_csv>
    python manage.py import_helloasso_payments --update <chemin_csv>
"""

from __future__ import annotations

import csv
from datetime import datetime
from decimal import Decimal, InvalidOperation
from pathlib import Path

from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.utils import timezone

from apps.datalake.models import HelloAssoPayment


class Command(BaseCommand):
    help = "Importe les paiements HelloAsso depuis un fichier CSV d'export"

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
            help="Met à jour les enregistrements existants basés sur reference_paiement",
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
            count = HelloAssoPayment.objects.count()
            if count > 0:
                self.stdout.write(
                    self.style.WARNING(
                        f"Suppression de {count} enregistrements existants..."
                    )
                )
                HelloAssoPayment.objects.all().delete()

        # Import des données
        self.stdout.write(f"Importation depuis {file_path.name}...")

        created_count = 0
        updated_count = 0
        error_count = 0
        errors = []

        try:
            with open(file_path, "r", encoding="utf-8-sig") as csvfile:
                # HelloAsso utilise des point-virgules comme séparateur
                reader = csv.DictReader(csvfile, delimiter=";")

                for line_number, row in enumerate(
                    reader, start=2
                ):  # Start at 2 (header is 1)
                    try:
                        with transaction.atomic():
                            data = self._parse_row(
                                row, str(file_path.name), line_number
                            )

                            if update_mode and data.get("reference_paiement"):
                                obj, created = (
                                    HelloAssoPayment.objects.update_or_create(
                                        reference_paiement=data["reference_paiement"],
                                        defaults=data,
                                    )
                                )
                                if created:
                                    created_count += 1
                                else:
                                    updated_count += 1
                            else:
                                HelloAssoPayment.objects.create(**data)
                                created_count += 1

                    except Exception as e:
                        error_count += 1
                        ref_paiement = row.get("Référence paiement", "N/A")
                        error_msg = f"Ligne {line_number}: {ref_paiement} - {str(e)}"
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
                    f"\n✅ Import terminé avec succès: {total} paiements importés"
                )
            )

    def _parse_row(self, row: dict, fichier_source: str, ligne_source: int) -> dict:
        """Parse une ligne CSV et retourne un dictionnaire pour créer un HelloAssoPayment."""

        def parse_datetime(value: str) -> datetime | None:
            """Parse une date au format français DD/MM/YYYY HH:MM:SS."""
            if not value or value.strip() == "":
                return None
            try:
                # Format: 25/09/2025 09:00:23
                dt = datetime.strptime(value.strip(), "%d/%m/%Y %H:%M:%S")
                return timezone.make_aware(dt, timezone.get_current_timezone())
            except ValueError:
                return None

        def parse_date(value: str) -> datetime.date | None:
            """Parse une date au format français DD/MM/YYYY."""
            if not value or value.strip() == "":
                return None
            try:
                # Format: 09/09/2025
                return datetime.strptime(value.strip(), "%d/%m/%Y").date()
            except ValueError:
                return None

        def parse_decimal(value: str) -> Decimal | None:
            """Parse un nombre décimal (format français avec virgule)."""
            if not value or value.strip() == "":
                return None
            try:
                # Remplacer la virgule par un point et supprimer les espaces
                clean_value = value.strip().replace(",", ".").replace(" ", "")
                return Decimal(clean_value)
            except (InvalidOperation, ValueError):
                return None

        def parse_bool(value: str) -> bool:
            """Parse un booléen (Oui/Non)."""
            if not value:
                return False
            return value.strip().lower() in ("oui", "yes", "1", "true")

        return {
            # Identifiants de transaction
            "reference_commande": row.get("Référence commande", "").strip(),
            "reference_paiement": row.get("Référence paiement", "").strip(),
            # Montants
            "montant_total": parse_decimal(row.get("Montant total", ""))
            or Decimal("0.00"),
            "montant_tarif": parse_decimal(row.get("Montant du tarif", "")),
            "montant_options": parse_decimal(row.get("Montant des options", "")),
            "don_supplementaire": parse_decimal(row.get("Don supplémentaire", "")),
            # Code promo
            "code_promo": row.get("Code Promo", "").strip(),
            "montant_code_promo": parse_decimal(row.get("Montant du code promo", "")),
            # Dates
            "date_paiement": parse_datetime(row.get("Date du paiement", ""))
            or timezone.now(),
            # Statut
            "statut_paiement": row.get("Statut du paiement", "").strip(),
            # Versement
            "verse": parse_bool(row.get("Versé", "")),
            "date_versement": parse_date(row.get("Date du versement", "")),
            # Informations du payeur
            "nom_payeur": row.get("Nom payeur", "").strip(),
            "prenom_payeur": row.get("Prénom payeur", "").strip(),
            "email_payeur": row.get("Email payeur", "").strip(),
            "date_naissance": parse_date(row.get("Date de naissance", "")),
            # Adresse du payeur
            "adresse_payeur": row.get("Adresse payeur", "").strip(),
            "code_postal_payeur": row.get("Code Postal payeur", "").strip(),
            "ville_payeur": row.get("Ville payeur", "").strip(),
            "pays_payeur": row.get("Pays payeur", "").strip(),
            # Informations entreprise
            "raison_sociale": row.get("Raison sociale", "").strip(),
            "siren": row.get("SIREN", "").strip(),
            "forme_juridique": row.get("Forme juridique", "").strip(),
            # Informations campagne
            "campagne": row.get("Campagne", "").strip(),
            "type_campagne": row.get("Type de campagne", "").strip(),
            "type_paiement": row.get("Type", "").strip(),
            # Moyen de paiement
            "moyen_paiement": row.get("Moyen de paiement", "").strip(),
            # Documents
            "url_attestation": row.get("Attestation", "").strip(),
            "recu_fiscal": row.get("Reçu fiscal", "").strip(),
            "numero_recu": row.get("Numéro de reçu", "").strip(),
            # Commentaire
            "commentaire": row.get("Commentaire", "").strip(),
            # Métadonnées d'importation
            "fichier_source": fichier_source,
            "ligne_source": ligne_source,
            "statut_traitement": "en_attente",
        }
