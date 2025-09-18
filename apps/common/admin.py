# apps/common/admin.py
from django.contrib import admin
from .models import Pays, CodePostal, Adresse

@admin.register(Pays)
class PaysAdmin(admin.ModelAdmin):
    list_display = ("nom", "code_iso", "continent", "devise_code", "is_ue", "is_zone_euro")
    list_filter = ("continent", "is_ue", "is_zone_euro")
    search_fields = ("nom", "code_iso", "nom_anglais", "code_iso3")
    ordering = ("nom",)
    readonly_fields = ("code_iso", "code_iso3", "code_numerique")
    fieldsets = (
        (None, {
            "fields": ("nom", "nom_anglais", "code_iso", "code_iso3", "code_numerique", "continent")
        }),
        ("Économie", {
            "fields": ("devise_code", "devise_nom", "is_ue", "is_zone_euro")
        }),
        ("Téléphone", {
            "fields": ("prefixe_telephone",)
        }),
    )

@admin.register(CodePostal)
class CodePostalAdmin(admin.ModelAdmin):
    list_display = ("code", "ville", "pays", "region", "is_valide")
    list_filter = ("pays", "is_valide")
    search_fields = ("code", "ville", "region")
    ordering = ("pays", "code")
    list_editable = ("is_valide",)
    autocomplete_fields = ("pays",)

@admin.register(Adresse)
class AdresseAdmin(admin.ModelAdmin):
    list_display = ("ligne1", "code_postal", "ville", "pays", "is_verified")
    list_filter = ("pays", "is_verified")
    search_fields = ("ligne1", "ligne2", "code_postal", "ville", "region_etat")
    ordering = ("ville", "ligne1")
    autocomplete_fields = ("pays",)
    readonly_fields = ("is_verified", "verification_source", "date_verification")
    fieldsets = (
        (None, {
            "fields": ("ligne1", "ligne2", "code_postal", "ville", "region_etat", "pays")
        }),
        ("Géolocalisation", {
            "fields": ("latitude", "longitude")
        }),
        ("Vérification", {
            "fields": ("is_verified", "verification_source", "date_verification")
        }),
    )