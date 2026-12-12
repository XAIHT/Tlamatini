# Tlamatini Author Banner — Created by Angela López Mendoza · @angelahack1
"""Align stock examples with the actual chat guards and tool contracts."""
from django.db import migrations

from agent.prompt_catalog_v2 import apply_corrections


def backwards(apps, schema_editor):
    apply_corrections(apps, schema_editor, reverse=True)


class Migration(migrations.Migration):
    dependencies = [("agent", "0229_compact_prompt_catalog")]
    operations = [migrations.RunPython(apply_corrections, backwards)]
