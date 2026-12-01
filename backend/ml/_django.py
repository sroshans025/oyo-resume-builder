"""Configures Django for offline scripts that reuse the rule-based code as a baseline."""

import os


def setup() -> None:
    os.environ.setdefault("DJANGO_SETTINGS_MODULE", "infyro.settings")
    os.environ.setdefault("INFYRO_ALLOW_INSECURE_KEY", "1")
    import django

    django.setup()
