from django import forms
from django.contrib.auth.forms import AuthenticationForm
from django.core.exceptions import ValidationError
from .models import User


class PasswordResetForm(forms.Form):
    """Formulaire pour demander une réinitialisation de mot de passe"""

    email = forms.EmailField(
        label="Adresse email",
        widget=forms.EmailInput(
            attrs={
                "class": "form-control",
                "placeholder": "votre@email.com",
                "autocomplete": "email",
            }
        ),
    )

    def clean_email(self):
        email = self.cleaned_data.get("email")
        if email:
            # Pas besoin de vérifier si l'utilisateur existe ici pour des raisons de sécurité
            # La vérification se fait dans la vue
            return email.lower()
        return email


class SetNewPasswordForm(forms.Form):
    """Formulaire pour définir un nouveau mot de passe"""

    password1 = forms.CharField(
        label="Nouveau mot de passe",
        widget=forms.PasswordInput(
            attrs={
                "class": "form-control",
                "placeholder": "Nouveau mot de passe",
                "autocomplete": "new-password",
            }
        ),
        min_length=8,
        help_text="Minimum 8 caractères",
    )

    password2 = forms.CharField(
        label="Confirmer le mot de passe",
        widget=forms.PasswordInput(
            attrs={
                "class": "form-control",
                "placeholder": "Confirmer le mot de passe",
                "autocomplete": "new-password",
            }
        ),
    )

    def clean(self):
        cleaned_data = super().clean()
        password1 = cleaned_data.get("password1")
        password2 = cleaned_data.get("password2")

        if password1 and password2:
            if password1 != password2:
                raise ValidationError("Les mots de passe ne correspondent pas.")

        return cleaned_data


class CustomLoginForm(AuthenticationForm):
    """Formulaire de connexion personnalisé avec email ou username"""

    username = forms.CharField(
        label="Email ou nom d'utilisateur",
        widget=forms.TextInput(
            attrs={
                "class": "form-control",
                "placeholder": "email@exemple.com ou username",
                "autocomplete": "username",
            }
        ),
    )

    password = forms.CharField(
        label="Mot de passe",
        widget=forms.PasswordInput(
            attrs={
                "class": "form-control",
                "placeholder": "Mot de passe",
                "autocomplete": "current-password",
            }
        ),
    )

    def clean_username(self):
        username = self.cleaned_data.get("username")
        if username:
            # Permettre la connexion par email ou username
            if "@" in username:
                # C'est un email, le normaliser
                username = username.lower()
            return username
        return username
