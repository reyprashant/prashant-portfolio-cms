from django.apps import AppConfig


class PortfolioConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'portfolio'
    verbose_name = 'Portfolio site'

    def ready(self):
        from . import signals  # noqa: F401  (connects the frontend revalidation hooks)
