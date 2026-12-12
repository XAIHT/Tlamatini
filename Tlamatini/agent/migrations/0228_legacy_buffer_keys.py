# Tlamatini Author Banner — Created by Angela López Mendoza · @angelahack1
"""Rename the original buffer generator without changing IDs or enable flags."""
from django.db import migrations


# The spelling without a separator belongs to the *new* ML-KEM / ML-DSA
# generator. Keep these comparisons exact, including on migrated installations.
_LABELS = (
    ("Agent", "agentDescription", ("Kyber-KeyGen", "Kyber Keygen", "kyber_keygen"),
     "LegacyBufferKeys"),
    ("Tool", "toolDescription", ("Chat-Agent-Kyber-Keygen",),
     "Chat-Agent-LegacyBufferKeys"),
)


def _rename(apps, schema_editor, *, reverse):
    for model, field, aliases, current in _LABELS:
        rows = apps.get_model("agent", model).objects.using(schema_editor.connection.alias)
        sources, target = ((current,), aliases[0]) if reverse else (aliases, current)
        # Startup may already have rebuilt the catalog from the new template.
        # In that case the user's existing choice takes precedence.
        if not rows.filter(**{field: target}).exists():
            rows.filter(**{field + "__in": sources}).update(**{field: target})


def forwards(apps, schema_editor):
    _rename(apps, schema_editor, reverse=False)


def backwards(apps, schema_editor):
    _rename(apps, schema_editor, reverse=True)


class Migration(migrations.Migration):
    dependencies = [("agent", "0227_post_quantum_agents")]
    operations = [migrations.RunPython(forwards, backwards)]
