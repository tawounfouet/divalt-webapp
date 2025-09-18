# Import de tous les modèles pour qu'ils soient accessibles depuis le package models
from .profil_adherent import ProfilAdherent
from .profil_adherent_historique import ProfilAdherentHistorique

__all__ = [
    'ProfilAdherent',
    'ProfilAdherentHistorique',
]
