from django.apps import AppConfig


class AccountsConfig(AppConfig):
    name = "accounts"

    def ready(self) -> None:
        from django.contrib.auth.signals import user_logged_in

        from accounts.apparaat import bij_inloggen

        user_logged_in.connect(bij_inloggen, dispatch_uid="accounts.nieuw_apparaat")
