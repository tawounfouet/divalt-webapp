from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.views import View
from django.views.generic import FormView
from django.urls import reverse_lazy
from django.utils import timezone
from django.http import JsonResponse
from datetime import timedelta
from django.contrib.auth import login
from django.core.exceptions import ValidationError

from .models import User, PasswordResetToken
from apps.core.services import EmailService, NotificationService


class PasswordResetRequestView(FormView):
    """
    Vue pour demander une réinitialisation de mot de passe

    QUAND: Utilisateur clique sur "Mot de passe oublié"
    COMMENT: Crée un PasswordResetToken et envoie un email
    """

    template_name = "authentication/password_reset_request.html"
    success_url = reverse_lazy("auth:password_reset_sent")

    def post(self, request):
        email = request.POST.get("email")

        if not email:
            messages.error(request, "Email requis")
            return render(request, self.template_name)

        try:
            user = User.objects.get(email__iexact=email, is_active=True)

            # 1. INVALIDER les anciens tokens non utilisés (sécurité)
            PasswordResetToken.objects.filter(user=user, used=False).update(used=True)

            # 2. CRÉER un nouveau token
            reset_token = PasswordResetToken.objects.create(
                user=user,
                expires_at=timezone.now() + timedelta(hours=24),
                ip_address=request.META.get("REMOTE_ADDR"),
            )

            # 3. ENVOYER l'email de réinitialisation
            email_service = EmailService()
            reset_url = request.build_absolute_uri(
                f"/auth/password-reset-confirm/{reset_token.token}/"
            )

            email_service.send_template_email(
                to_emails=[user.email],
                subject="Réinitialisation de votre mot de passe",
                template_name="authentication/emails/password_reset.html",
                context={
                    "user": user,
                    "reset_url": reset_url,
                    "token": reset_token,
                    "expires_in": "24 heures",
                },
            )

            # 4. CRÉER une notification dans l'app
            notification_service = NotificationService()
            notification_service.create_and_send_notification(
                recipient=user,
                title="Demande de réinitialisation de mot de passe",
                message=f"Une demande de réinitialisation a été effectuée pour votre compte.",
                notification_type="INFO",
                priority="HIGH",
            )

            messages.success(
                request, "Un email de réinitialisation a été envoyé à votre adresse."
            )

        except User.DoesNotExist:
            # Ne pas révéler si l'email existe ou non (sécurité)
            messages.success(
                request,
                "Un email de réinitialisation a été envoyé si votre adresse existe.",
            )

        return redirect(self.success_url)


class PasswordResetConfirmView(View):
    """
    Vue pour confirmer la réinitialisation avec le token

    QUAND: Utilisateur clique sur le lien reçu par email
    COMMENT: Valide le token et permet de définir un nouveau mot de passe
    """

    template_name = "authentication/password_reset_confirm.html"

    def get(self, request, token):
        """Afficher le formulaire de nouveau mot de passe"""

        # 1. RÉCUPÉRER et VALIDER le token
        try:
            reset_token = get_object_or_404(PasswordResetToken, token=token)

            if not reset_token.is_valid:
                if reset_token.used:
                    messages.error(
                        request, "Ce lien de réinitialisation a déjà été utilisé."
                    )
                elif reset_token.is_expired:
                    messages.error(request, "Ce lien de réinitialisation a expiré.")
                else:
                    messages.error(request, "Ce lien de réinitialisation est invalide.")

                return redirect("auth:password_reset_request")

        except Exception:
            messages.error(request, "Lien de réinitialisation invalide.")
            return redirect("auth:password_reset_request")

        return render(
            request,
            self.template_name,
            {"token": reset_token, "user": reset_token.user},
        )

    def post(self, request, token):
        """Traiter le nouveau mot de passe"""

        # 1. VALIDER le token
        try:
            reset_token = get_object_or_404(PasswordResetToken, token=token)

            if not reset_token.is_valid:
                messages.error(request, "Token invalide ou expiré.")
                return redirect("auth:password_reset_request")

        except Exception:
            messages.error(request, "Token invalide.")
            return redirect("auth:password_reset_request")

        # 2. VALIDER les mots de passe
        password1 = request.POST.get("password1")
        password2 = request.POST.get("password2")

        if not password1 or not password2:
            messages.error(request, "Tous les champs sont requis.")
            return render(
                request,
                self.template_name,
                {"token": reset_token, "user": reset_token.user},
            )

        if password1 != password2:
            messages.error(request, "Les mots de passe ne correspondent pas.")
            return render(
                request,
                self.template_name,
                {"token": reset_token, "user": reset_token.user},
            )

        if len(password1) < 8:
            messages.error(
                request, "Le mot de passe doit contenir au moins 8 caractères."
            )
            return render(
                request,
                self.template_name,
                {"token": reset_token, "user": reset_token.user},
            )

        # 3. CHANGER le mot de passe
        user = reset_token.user
        user.set_password(password1)
        user.save()

        # 4. MARQUER le token comme utilisé
        reset_token.mark_as_used()

        # 5. INVALIDER toutes les sessions existantes (sécurité)
        from django.contrib.sessions.models import Session

        for session in Session.objects.all():
            session_data = session.get_decoded()
            if session_data.get("_auth_user_id") == str(user.id):
                session.delete()

        # 6. NOTIFICATION de sécurité
        notification_service = NotificationService()
        notification_service.create_and_send_notification(
            recipient=user,
            title="Mot de passe modifié avec succès",
            message="Votre mot de passe a été modifié avec succès. Si ce n'était pas vous, contactez immédiatement le support.",
            notification_type="SUCCESS",
            priority="HIGH",
        )

        # 7. AUDIT LOG
        user.create_audit_log(
            action_type="PASSWORD_RESET",
            description="Mot de passe réinitialisé via token",
            request=request,
        )

        messages.success(
            request,
            "Votre mot de passe a été modifié avec succès. Vous pouvez maintenant vous connecter.",
        )

        return redirect("auth:login")


class PasswordResetSentView(View):
    """Vue d'information après envoi de l'email"""

    def get(self, request):
        return render(request, "authentication/password_reset_sent.html")
