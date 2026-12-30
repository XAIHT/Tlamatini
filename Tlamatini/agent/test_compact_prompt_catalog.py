# Tlamatini Author Banner — Angela López Mendoza · @angelahack1
"""Check real seeded prompt rows and the authenticated response in Django's test DB."""

import hashlib
import re
import secrets
from collections import Counter

from django.apps import apps
from django.contrib.auth import get_user_model
from django.db import connection
from django.test import TestCase

from agent.models import Prompt
from agent.prompt_catalog_v1 import migrate as compact
from agent.prompt_catalog_v2 import REVISIONS, apply_corrections, revised, title_for


def migrate(apps, editor, reverse=False):
    """Exercise the exact data operations in Django migration order."""
    operations = (apply_corrections, compact) if reverse else (compact, apply_corrections)
    for operation in operations:
        operation(apps, editor, reverse=reverse)

_FIELDS = re.compile(r"\[\[.*?\]\]|\{\{.*?\}\}", re.DOTALL)


def _digest(body):
    return hashlib.sha256(body.encode("utf-8")).hexdigest()


def _snapshot():
    return {p["idPrompt"]: p for p in Prompt.objects.values()}


class CompactPromptCatalogTests(TestCase):
    # Cards added by later migrations are not part of the revisions checked here
    # (Tlamatini-Controller and Tlachihuani-Controller: their own tests cover them).
    LATER_CARDS = {"getting_started": (45, 46, 47, 48, 49)}

    def setUp(self):
        for category, ranks in self.LATER_CARDS.items():
            Prompt.objects.filter(category=category, sort_rank__in=ranks).delete()

    def test_every_card_round_trips_with_all_fields_and_unique_titles(self):
        cards = list(Prompt.objects.filter(hidden=False))
        keys = [(p.category, p.sort_rank) for p in cards]
        self.assertTrue(cards)
        self.assertCountEqual(keys, REVISIONS.keys())
        titles = set()
        before = after = 0
        for card in cards:
            key = (card.category, card.sort_rank)
            with self.subTest(prompt=card.pk, key=key):
                revision = REVISIONS[key]
                body = card.promptContent
                self.assertTrue(body.strip())
                self.assertEqual(_digest(body), revision.after)
                self.assertEqual(title_for(*key, body), revision.title)
                self.assertTrue(revision.title.strip())
                self.assertNotIn("\n", revision.title)
                self.assertNotIn(revision.title.casefold(), titles)
                titles.add(revision.title.casefold())

                original = revised(body, revision, reverse=True)
                self.assertEqual(_digest(original), revision.before)
                self.assertEqual(revised(original, revision), body)
                # Reordering fields is fine. Losing a repeated value is not.
                old = Counter(_FIELDS.findall(original))
                new = Counter(_FIELDS.findall(body))
                self.assertFalse(old - new, "A user or runtime field changed or disappeared")
                self.assertTrue(all(field.startswith("[[") and field[2:-2].strip()
                                    for field in new - old))
                self.assertLessEqual(len(body), len(original))
                self.assertEqual(revision.seed_id, card.pk)
                before += len(original)
                after += len(body)
        self.assertLess(after, before)

    def test_only_visible_stock_content_changes_in_both_directions(self):
        fresh = _snapshot()
        # Use the real connection and data operation, without applying DDL
        # or moving the test database's migration recorder.
        editor = connection.schema_editor()
        migrate(apps, editor, reverse=True)
        previous = _snapshot()
        self.assertEqual(previous.keys(), fresh.keys())
        self.assertNotEqual(previous, fresh)
        for pk, row in fresh.items():
            with self.subTest(prompt=pk):
                if row["hidden"]:
                    self.assertEqual(previous[pk], row)
                    continue
                old = previous[pk]["promptContent"]
                self.assertEqual(_digest(old), REVISIONS[row["category"], row["sort_rank"]].before)
                self.assertEqual(previous[pk], {**row, "promptContent": old})
        migrate(apps, editor, reverse=True)
        self.assertEqual(_snapshot(), previous)
        migrate(apps, editor)
        self.assertEqual(_snapshot(), fresh)
        migrate(apps, editor)
        self.assertEqual(_snapshot(), fresh)

    def _preserve_changes(self, reverse):
        changes = [
            {"promptContent": "My edited request\n[[ local value ]]"},
            {"promptName": "my-local-name"},
            {"category": "my-local-group"},
            {"sort_rank": 0},
            {"hidden": True},
        ]
        # Pick cards that would otherwise change, plus an untouched control.
        targets = [
            card.pk for card in Prompt.objects.filter(hidden=False).order_by("pk")
            if (rev := REVISIONS[card.category, card.sort_rank]).before != rev.after
        ]
        self.assertGreater(len(targets), len(changes))
        for pk, edit in zip(targets, changes):
            Prompt.objects.filter(pk=pk).update(**edit)
        initial = _snapshot()
        migrate(apps, connection.schema_editor(), reverse=reverse)
        result = _snapshot()
        for pk in targets[:len(changes)]:
            with self.subTest(prompt=pk):
                self.assertEqual(result[pk], initial[pk])
        control = targets[len(changes)]
        self.assertNotEqual(result[control]["promptContent"], initial[control]["promptContent"])

    def test_exact_copies_are_not_migrated_or_rolled_back(self):
        original = _snapshot()
        for number in (2, 132):
            copy = {**original[number], "idPrompt": 900 + number,
                    "promptName": f"prompt-{900 + number}"}
            Prompt.objects.create(**copy)
        before = _snapshot()
        for reverse in (True, True, False, False):
            migrate(apps, connection.schema_editor(), reverse=reverse)
            current = _snapshot()
            for number in (2, 132):
                self.assertEqual(current[900 + number], before[900 + number])
                self.assertEqual(current[number] != before[number], reverse)

    def test_shifted_append_only_card_and_ambiguous_copies(self):
        saved = _snapshot()[132]
        Prompt.objects.filter(pk=132).update(idPrompt=800, promptName="prompt-800")
        migrate(apps, connection.schema_editor(), reverse=True)
        old = _snapshot()[800]
        self.assertNotEqual(old["promptContent"], saved["promptContent"])
        Prompt.objects.create(**{**old, "idPrompt": 801, "promptName": "prompt-801"})
        migrate(apps, connection.schema_editor())
        self.assertEqual(Prompt.objects.get(pk=800).promptContent, old["promptContent"])
        self.assertEqual(Prompt.objects.get(pk=801).promptContent, old["promptContent"])

    def test_upgrade_keeps_local_changes(self):
        migrate(apps, connection.schema_editor(), reverse=True)
        self._preserve_changes(reverse=False)

    def test_rollback_keeps_local_changes(self):
        self._preserve_changes(reverse=True)

    def test_authenticated_catalog_serves_exact_text_and_no_stale_title(self):
        password = secrets.token_urlsafe(24)
        user = get_user_model().objects.create_user(username="catalog-v1-reader", password=password)
        self.assertTrue(self.client.login(username=user.username, password=password))

        def fetch():
            response = self.client.get("/agent/list_prompts/")
            self.assertEqual(response.status_code, 200)
            return response.json()["prompts"]

        cards = {p.pk: p for p in Prompt.objects.filter(hidden=False)}
        payload = fetch()
        self.assertCountEqual([p["index"] for p in payload], cards.keys())
        for item in payload:
            card = cards[item["index"]]
            with self.subTest(prompt=card.pk):
                self.assertEqual(item["content"], card.promptContent)
                self.assertEqual(item["name"], card.promptName)
                self.assertEqual(item["category"], card.category)
                self.assertEqual(item["title"], REVISIONS[card.category, card.sort_rank].title)

        card = next(iter(cards.values()))
        custom = card.promptContent + "\nLocal revision"
        Prompt.objects.filter(pk=card.pk).update(promptContent=custom)
        self.assertEqual(title_for(card.category, card.sort_rank, custom), "")
        self.assertEqual(title_for("unknown", 0, card.promptContent), "")
        served = next(item for item in fetch() if item["index"] == card.pk)
        self.assertEqual(served["content"], custom)
        self.assertEqual(served["title"], "")
