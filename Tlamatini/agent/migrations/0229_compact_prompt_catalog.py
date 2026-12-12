"""Shorten exact defaults only. Retain user edits and stable prompt identifiers."""
from django.db import migrations

from agent.prompt_catalog_v1 import migrate


def backwards(apps, schema_editor):
    migrate(apps, schema_editor, reverse=True)


class Migration(migrations.Migration):
    dependencies = [("agent", "0228_legacy_buffer_keys")]
    operations = [migrations.RunPython(migrate, backwards)]
