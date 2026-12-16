from django.apps import AppConfig

class CoreConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "core"
    verbose_name = "Р—РЅР°РєРѕРјСЃС‚РІР°"
    def ready(self):
        import core.signals  # noqa: F401