"""Refreshes the opted-in training store.

    python manage.py export_training_data

Writes de-identified rows for every user with ml_training_consent=True to
ML_DATA_DIR/contributed/ and removes files of users who withdrew consent. Prints
counts only — never content."""

from django.core.management.base import BaseCommand

from apps.accounts.models import User
from apps.intelligence.ml_data import contributed_dir, export_user, pseudonym


class Command(BaseCommand):
    help = "Export de-identified, opted-in user content for in-house model training."

    def handle(self, *args, **opts):
        users, rows, keep = 0, 0, set()
        for user in User.objects.filter(profile__ml_training_consent=True, is_demo=False).select_related("profile"):
            n = export_user(user)
            users += 1
            rows += n
            keep.add(f"{pseudonym(user)}.jsonl")
        removed = 0
        folder = contributed_dir()
        if folder.exists():
            for f in folder.glob("*.jsonl"):
                if f.name not in keep:
                    f.unlink()
                    removed += 1
        self.stdout.write(f"Exported {rows} rows for {users} consenting user(s); removed {removed} stale file(s).")
