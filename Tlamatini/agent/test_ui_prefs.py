"""Every account's interface is saved on the server and comes back on reopen.

Covers agent/ui_prefs.py: which browser keys are saved per account, the
installation identity that resets every account after a reinstall, the save
and reset endpoints, the boot data each panel receives, and the files that
carry installation.json (installer, self-update, build, source snapshot).
"""
import json
import os
import re
import shutil
import tempfile
from pathlib import Path
from unittest import mock

from django.conf import settings
from django.contrib.auth import get_user_model
from django.contrib.auth.models import AnonymousUser
from django.test import RequestFactory, SimpleTestCase, TestCase
from django.urls import reverse

from . import interaction_settings, terminal_hub, ui_prefs
from .models import InteractionSettings, UiInstallation, UiPreferences

AGENT_DIR = Path(__file__).resolve().parent
REPO_ROOT = AGENT_DIR.parent.parent
TEMPLATES = AGENT_DIR / "templates" / "agent"
JS_DIR = AGENT_DIR / "static" / "agent" / "js"
PAGES = ("agent_page.html", "agentic_control_panel.html", "prompt_flow_panel.html")


def make_user(name):
    return get_user_model().objects.create_user(name, password="test-only")


class _PrivateInstallation:
    """installation.json lives in a private folder: a test never touches the real one."""

    def setUp(self):
        super().setUp()
        folder = tempfile.mkdtemp(prefix="ui-prefs-test-")
        self.addCleanup(shutil.rmtree, folder, True)
        self.path = os.path.join(folder, ui_prefs.INSTALLATION_FILE)
        patcher = mock.patch.object(ui_prefs, "installation_path", return_value=self.path)
        patcher.start()
        self.addCleanup(patcher.stop)
        ui_prefs._reconciled = None
        self.addCleanup(setattr, ui_prefs, "_reconciled", None)

    def write_identity(self, install_id, origin="installer"):
        with open(self.path, "w", encoding="utf-8") as handle:
            json.dump({"install_id": install_id, "origin": origin}, handle)
        ui_prefs._reconciled = None  # the next start of Tlamatini reads it again


class ReconcileTests(_PrivateInstallation, TestCase):
    def setUp(self):
        super().setUp()
        self.ana = make_user("ui-ana")
        self.bea = make_user("ui-bea")

    def remember(self, user):
        UiPreferences.objects.create(user=user, revision=1, data={
            "values": {"session:acpxEnabled": "true"},
            "stamps": {"session:acpxEnabled": 1000},
            "reset_at": 0,
        })
        InteractionSettings.objects.create(user=user, preferences={}, revision=3)

    def test_a_new_installation_starts_every_account_with_the_default_interface(self):
        self.remember(self.ana)
        self.remember(self.bea)
        self.write_identity("install-one")
        self.assertEqual(ui_prefs.reconcile(), "install-one")
        self.assertFalse(UiPreferences.objects.exists())
        self.assertFalse(InteractionSettings.objects.exists())
        row = UiInstallation.objects.get(pk=1)
        self.assertEqual(row.install_id, "install-one")
        self.assertFalse(row.adopt_legacy)

    def test_a_reinstall_resets_every_account(self):
        self.write_identity("install-one")
        ui_prefs.reconcile()
        self.remember(self.ana)
        self.remember(self.bea)
        self.write_identity("install-two")
        self.assertEqual(ui_prefs.reconcile(), "install-two")
        self.assertFalse(UiPreferences.objects.exists())
        self.assertFalse(InteractionSettings.objects.exists())
        row = UiInstallation.objects.get(pk=1)
        self.assertEqual(row.install_id, "install-two")
        self.assertFalse(row.adopt_legacy)

    def test_reopening_or_updating_the_same_installation_keeps_every_account(self):
        self.write_identity("install-one")
        ui_prefs.reconcile()
        self.remember(self.ana)
        ui_prefs._reconciled = None  # Tlamatini closed and opened again
        self.assertEqual(ui_prefs.reconcile(), "install-one")
        self.assertEqual(UiPreferences.objects.count(), 1)
        self.assertEqual(InteractionSettings.objects.count(), 1)

    def test_the_first_start_without_an_identity_creates_one_and_keeps_the_browser_values(self):
        install_id = ui_prefs.reconcile()
        self.assertTrue(install_id)
        with open(self.path, encoding="utf-8") as handle:
            saved = json.load(handle)
        self.assertEqual(saved["install_id"], install_id)
        self.assertEqual(saved["origin"], "runtime")
        self.assertTrue(UiInstallation.objects.get(pk=1).adopt_legacy)

    def test_a_damaged_identity_resets_nothing_and_is_never_replaced(self):
        self.write_identity("install-one")
        ui_prefs.reconcile()
        self.remember(self.ana)
        with open(self.path, "w", encoding="utf-8") as handle:
            handle.write("{ damaged")
        ui_prefs._reconciled = None
        self.assertIsNone(ui_prefs.reconcile())
        with open(self.path, encoding="utf-8") as handle:
            self.assertEqual(handle.read(), "{ damaged")
        self.assertEqual(UiPreferences.objects.count(), 1)
        self.assertEqual(UiInstallation.objects.get(pk=1).install_id, "install-one")

    def test_an_identity_saved_with_a_byte_order_mark_is_read(self):
        with open(self.path, "w", encoding="utf-8-sig") as handle:
            json.dump({"install_id": "bom-install", "origin": "installer"}, handle)
        self.assertEqual(ui_prefs.reconcile(), "bom-install")

    def test_creating_the_identity_never_overwrites_one_that_already_exists(self):
        self.write_identity("first-writer")
        self.assertEqual(ui_prefs._create_identity(self.path)["install_id"], "first-writer")

    def test_terminater_and_live_editor_settings_are_reset_before_they_are_read(self):
        self.write_identity("install-one")
        ui_prefs.reconcile()
        InteractionSettings.objects.create(user=self.ana, preferences={}, revision=7)
        self.write_identity("install-two")
        _preferences, revision = interaction_settings.snapshot(self.ana.pk)
        self.assertEqual(revision, 0)
        self.assertFalse(InteractionSettings.objects.exists())


class ManagedKeyTests(SimpleTestCase):
    def test_everything_an_account_customises_is_saved(self):
        keys = [
            "local:tlamatini.chat.views.v1.5",
            "local:tlamatini.chat.layout.v1.5",
            "local:tlamatini.terminals.v1.5",
            "local:tlamatini.interaction.appearance.v1.5",
            "local:tlamatini.acp.layout.v1.5",
            "local:tlamatini.prompting-flow.layout.v1.5",
            "local:tlamatini.usage.range.v1.5",
            "local:tlm_avatar_size",
            "local:tlm_voice_settings",
            "local:tlm_voice_mode_v1",
            "local:tlm_mic_settings_v1",
            "local:acp-canvas-grid",
            "local:tlm_compact_dialog_hidden:qwen2.5:latest",
            "session:multiTurnEnabled",
            "session:execReportEnabled",
            "session:acpxEnabled",
            "session:askExecsEnabled",
            "session:stepByStepEnabled",
            "session:internetEnabled",
        ]
        for key in keys:
            with self.subTest(key=key):
                self.assertTrue(ui_prefs.is_managed(5, key))

    def test_other_accounts_and_unknown_keys_are_never_saved(self):
        keys = [
            "local:tlamatini.chat.layout.v1.6",
            "local:tlamatini.prompting-flow.draft.v1.5",
            "local:tlm_compact_dialog_hidden:",
            "session:tlm_avatar_size",
            "cookie:csrftoken",
            "local",
            "local:",
            "local:" + "x" * 300,
            42,
            None,
        ]
        for key in keys:
            with self.subTest(key=key):
                self.assertFalse(ui_prefs.is_managed(5, key))

    def test_every_saved_key_is_one_a_page_really_uses(self):
        code = "".join(
            path.read_text(encoding="utf-8")
            for path in sorted(JS_DIR.glob("*.js"))
            if path.name != "ui_prefs.js"
        )
        for template in ui_prefs.LOCAL_USER_KEYS:
            with self.subTest(key=template):
                self.assertIn(template.split("{user}")[0], code)
        shared = ui_prefs.LOCAL_SHARED_KEYS + ui_prefs.LOCAL_SHARED_PREFIXES + ui_prefs.SESSION_KEYS
        for key in shared:
            with self.subTest(key=key):
                self.assertIn(key, code)


class BootContextTests(_PrivateInstallation, TestCase):
    def setUp(self):
        super().setUp()
        self.write_identity("install-boot")
        ui_prefs.reconcile()  # this installation has already started once
        self.user = make_user("ui-boot")
        self.key = "local:tlamatini.chat.layout.v1.%d" % self.user.pk

    def boot(self, user):
        request = RequestFactory().get("/agent/agent/")
        request.user = user
        return ui_prefs.boot_context(request)

    def test_a_page_without_an_account_gets_nothing(self):
        self.assertIsNone(self.boot(AnonymousUser()))

    def test_a_new_account_has_nothing_saved(self):
        boot = self.boot(self.user)
        self.assertFalse(boot["exists"])
        self.assertEqual(boot["values"], {})
        self.assertEqual(boot["revision"], 0)

    def test_each_panel_receives_the_account_saved_interface(self):
        UiPreferences.objects.create(user=self.user, revision=4, data={
            "values": {self.key: '{"seam":35}', "local:not-a-managed-key": "x"},
            "stamps": {self.key: 1000},
            "reset_at": 500,
        })
        boot = self.boot(self.user)
        self.assertEqual(boot["user"], str(self.user.pk))
        self.assertEqual(boot["install"], "install-boot")
        self.assertTrue(boot["exists"])
        self.assertFalse(boot["adopt"])
        self.assertEqual(boot["revision"], 4)
        self.assertEqual(boot["values"], {self.key: '{"seam":35}'})
        self.assertEqual(boot["stamps"], {self.key: 1000})
        self.assertEqual(boot["reset_at"], 500)
        self.assertEqual(boot["save_url"], reverse("ui_prefs_save"))
        self.assertEqual(boot["reset_url"], reverse("ui_prefs_reset"))
        self.assertEqual(boot["csrf_cookie"], settings.CSRF_COOKIE_NAME)
        self.assertTrue(boot["csrf"])
        self.assertIn("tlamatini.chat.layout.v1.%d" % self.user.pk, boot["managed"]["local"])
        self.assertIn("internetEnabled", boot["managed"]["session"])
        json.dumps(boot)  # the page receives it as JSON


class SaveAndResetTests(_PrivateInstallation, TestCase):
    def setUp(self):
        super().setUp()
        self.write_identity("install-save")
        self.install = ui_prefs.reconcile()
        self.user = make_user("ui-save")
        self.other = make_user("ui-other")
        self.client.force_login(self.user)
        self.key = "local:tlamatini.chat.layout.v1.%d" % self.user.pk

    def post(self, name, body):
        return self.client.post(reverse(name), data=json.dumps(body), content_type="application/json")

    def save(self, changes, **extra):
        body = {"user": str(self.user.pk), "install": self.install, "changes": changes}
        body.update(extra)
        return self.post("ui_prefs_save", body)

    def reset(self, **extra):
        body = {"user": str(self.user.pk), "install": self.install}
        body.update(extra)
        return self.post("ui_prefs_reset", body)

    def saved(self, user=None):
        row = UiPreferences.objects.filter(user=user or self.user).first()
        return row.data if row else None

    def test_a_change_is_saved_for_that_account_only(self):
        response = self.save({self.key: ['{"seam":40}', 1000]})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["applied"], 1)
        self.assertEqual(self.saved()["values"], {self.key: '{"seam":40}'})
        self.assertEqual(self.saved()["stamps"], {self.key: 1000})
        self.assertIsNone(self.saved(self.other))

    def test_an_older_change_never_replaces_a_newer_one(self):
        self.save({self.key: ["newer", 2000]})
        self.assertEqual(self.save({self.key: ["older", 1000]}).json()["applied"], 0)
        self.assertEqual(self.saved()["values"][self.key], "newer")

    def test_a_removed_value_is_forgotten(self):
        self.save({self.key: ["x", 1000]})
        self.save({self.key: [None, 1500]})
        self.assertNotIn(self.key, self.saved()["values"])
        self.assertEqual(self.saved()["stamps"][self.key], 1500)

    def test_keys_the_account_does_not_own_are_ignored(self):
        foreign = "local:tlamatini.chat.layout.v1.%d" % self.other.pk
        draft = "local:tlamatini.prompting-flow.draft.v1.%d" % self.user.pk
        response = self.save({foreign: ["x", 1000], draft: ["y", 1000]})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["applied"], 0)
        self.assertIsNone(self.saved())
        self.assertIsNone(self.saved(self.other))

    def test_a_page_of_another_account_is_refused(self):
        response = self.post("ui_prefs_save", {
            "user": str(self.other.pk), "install": self.install, "changes": {self.key: ["x", 1000]},
        })
        self.assertEqual(response.status_code, 409)
        self.assertEqual(response.json()["error"], "other_account")
        self.assertIsNone(self.saved())

    def test_a_page_opened_before_a_reinstall_is_refused(self):
        response = self.save({self.key: ["x", 1000]}, install="an-older-install")
        self.assertEqual(response.status_code, 409)
        self.assertEqual(response.json()["error"], "reinstalled")
        self.assertIsNone(self.saved())

    def test_only_a_signed_in_post_is_accepted(self):
        self.assertEqual(self.client.get(reverse("ui_prefs_save")).status_code, 405)
        self.client.logout()
        self.assertNotEqual(self.save({self.key: ["x", 1000]}).status_code, 200)
        self.assertNotEqual(self.reset(t=5000).status_code, 200)
        self.assertIsNone(self.saved())

    def test_unreadable_requests_are_refused(self):
        bad = self.client.post(reverse("ui_prefs_save"), data="{ damaged", content_type="application/json")
        self.assertEqual(bad.status_code, 400)
        for entry in ("not a pair", [42, 1000], ["x", "soon"], ["x", -1], ["x"]):
            with self.subTest(entry=entry):
                self.assertEqual(self.save({self.key: entry}).status_code, 400)
        self.assertEqual(self.save("not a dict").status_code, 400)
        self.assertIsNone(self.saved())

    def test_settings_that_are_too_large_are_refused(self):
        too_long_value = "x" * (ui_prefs.MAX_VALUE_CHARS + 1)
        self.assertEqual(self.save({self.key: [too_long_value, 1000]}).status_code, 413)
        keys = ui_prefs.managed_spec(self.user.pk)["local"][:9]
        too_much_in_all = {"local:" + key: ["y" * 60000, 1000] for key in keys}
        self.assertEqual(self.save(too_much_in_all).status_code, 413)
        too_long_body = "x" * (ui_prefs.MAX_BODY_BYTES + 1)
        response = self.client.post(reverse("ui_prefs_save"), data=too_long_body, content_type="application/json")
        self.assertEqual(response.status_code, 413)
        self.assertIsNone(self.saved())

    def test_reset_forgets_the_account_interface_and_its_terminal_and_editor_settings(self):
        self.save({self.key: ["x", 1000], "session:acpxEnabled": ["true", 1000]})
        InteractionSettings.objects.create(user=self.user, preferences={}, revision=2)
        InteractionSettings.objects.create(user=self.other, preferences={}, revision=2)
        response = self.reset(t=5000)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(self.saved(), {"values": {}, "stamps": {}, "reset_at": 5000})
        self.assertFalse(InteractionSettings.objects.filter(user=self.user).exists())
        self.assertTrue(InteractionSettings.objects.filter(user=self.other).exists())

    def test_a_change_made_before_the_reset_never_comes_back(self):
        self.reset(t=5000)
        self.assertEqual(self.save({self.key: ["late", 4000]}).json()["applied"], 0)
        self.assertEqual(self.save({self.key: ["new", 6000]}).json()["applied"], 1)
        self.assertEqual(self.saved()["values"], {self.key: "new"})

    def test_a_reset_of_another_account_is_refused(self):
        self.save({self.key: ["x", 1000]})
        response = self.post("ui_prefs_reset", {"user": str(self.other.pk), "install": self.install, "t": 5000})
        self.assertEqual(response.status_code, 409)
        self.assertEqual(self.saved()["values"], {self.key: "x"})

    def test_a_reset_without_a_time_uses_the_present(self):
        self.assertEqual(self.reset().status_code, 200)
        self.assertGreater(self.saved()["reset_at"], 1600000000000)

    def test_a_reset_hides_the_terminals_the_running_hub_remembers(self):
        # The hub keeps each account's Terminals area in memory and hands it to
        # every page that connects: a reset must clear it there too, or the
        # next page opens the terminals again.
        engine = terminal_hub.load_engine()
        hub = engine.TerminalHub(max_terminals=1)
        self.addCleanup(hub.shutdown)
        mine = hub.space(str(self.user.pk))
        mine.ui.update({"visible": True, "layout": "tile", "area": "full"})
        theirs = hub.space(str(self.other.pk))
        theirs.ui.update({"visible": True})
        heard = []
        mine.listeners.append(heard.append)
        with mock.patch.object(terminal_hub, "_HUB", hub):
            self.assertEqual(self.reset(t=5000).status_code, 200)
        self.assertEqual((mine.ui["visible"], mine.ui["layout"], mine.ui["area"]), (False, "tabs", "dock"))
        self.assertTrue(theirs.ui["visible"])
        self.assertEqual(heard[-1]["t"], "ui")  # the account's open pages hide the area at once
        self.assertFalse(heard[-1]["ui"]["visible"])

    def test_a_reset_never_starts_the_terminal_hub(self):
        with mock.patch.object(terminal_hub, "_HUB", None):
            self.assertEqual(self.reset(t=5000).status_code, 200)
            self.assertFalse(terminal_hub.hub_exists())


class PageWiringTests(SimpleTestCase):
    def read(self, name):
        return (TEMPLATES / name).read_text(encoding="utf-8")

    def test_every_panel_restores_the_interface_before_any_other_script_runs(self):
        for name in PAGES:
            html = self.read(name)
            with self.subTest(page=name):
                self.assertIn('json_script:"tlm-ui-prefs-boot"', html)
                first = re.search("agent/js/[A-Za-z0-9_.-]+[.]js", html).group(0)
                self.assertEqual(first, "agent/js/ui_prefs.js")
                self.assertLess(html.index("tlm-ui-prefs-boot"), html.index("agent/js/ui_prefs.js"))

    def test_every_panel_menu_offers_both_resets(self):
        expected = {
            "agent_page.html": ("views-reset-layout", "views-reset-all"),
            "agentic_control_panel.html": ("acp-reset-layout", "acp-reset-all"),
            "prompt_flow_panel.html": ("pmt-reset-layout", "pmt-reset-all"),
        }
        for name, ids in expected.items():
            html = self.read(name)
            with self.subTest(page=name):
                for element_id in ids:
                    self.assertIn('id="%s"' % element_id, html)
                self.assertIn("data-tlm-ui-reset-all", html)

    def test_the_three_panel_views_send_the_boot_data(self):
        views = (AGENT_DIR / "views.py").read_text(encoding="utf-8")
        self.assertIn("ui_prefs.boot_context(", views)
        self.assertGreaterEqual(views.count("ui_prefs_boot"), 3)

    def test_the_reset_asks_first_and_every_page_can_reach_the_saver(self):
        script = (JS_DIR / "ui_prefs.js").read_text(encoding="utf-8")
        markers = ("[data-tlm-ui-reset-all]", "tlmConfirm", "window.TlmUiPrefs", "tlm-ui-prefs-boot", "pagehide")
        for marker in markers:
            with self.subTest(marker=marker):
                self.assertIn(marker, script)

    def test_a_reset_never_shows_the_terminals_again(self):
        script = (JS_DIR / "ui_prefs.js").read_text(encoding="utf-8")
        reset = script[script.index("async function resetAll()"):script.index("document.addEventListener('click'")]
        # Nothing is saved while the reset runs, so what it hides is not saved back.
        self.assertLess(reset.index("stopped = true"), reset.index("boot.reset_url"))
        # The page hides the terminals before it resets their layout.
        self.assertLess(script.index("terminals.setVisible(false)"), script.index("terminals.resetLayout()"))
        dock = (JS_DIR / "terminater_dock.js").read_text(encoding="utf-8")
        # Resetting the layout keeps the area as it is; without "show" the hub would show it.
        self.assertIn("send({ t: 'layout', layout: 'tabs', area: 'dock', show: S.visible })", dock)


class CarriageTests(SimpleTestCase):
    def read(self, relative):
        return (REPO_ROOT / relative).read_text(encoding="utf-8")

    def test_every_install_writes_a_new_identity(self):
        source = self.read("install.py")
        self.assertIn('"installation.json"', source)
        self.assertIn('"origin": "installer"', source)

    def test_an_update_keeps_the_identity(self):
        self.assertIn("'installation.json'", self.read("apply_update.ps1"))
        self.assertIn("installation.json", self.read("Tlamatini/agent/self_update.py"))
        self.assertIn('"installation.json"', self.read("preserved_user_state.json"))

    def test_a_release_package_never_carries_an_identity(self):
        source = self.read("build.py")
        unlink = source.index('(dist_manage / "installation.json").unlink(missing_ok=True)')
        self.assertLess(unlink, source.index("zipfile.ZipFile(pending_zip"))

    def test_the_identity_stays_out_of_git_and_the_source_snapshot(self):
        self.assertIn("/installation.json", self.read(".gitignore"))
        self.assertIn("installation.json", self.read("copy_source_assets.py"))
        self.assertIn("agent/js/ui_prefs.js", self.read("build_runtime_assets.py"))
