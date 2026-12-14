# Tlamatini · Created by Angela López Mendoza · @angelahack1
# Tlamatini Author Banner — do not remove
"""Deterministic board, transport and post-upload checks. No device I/O."""
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase, mock

from agent.agents import tlamatini_hardware as hw


class BoardTests(TestCase):
    def setUp(self):
        root = TemporaryDirectory()
        self.addCleanup(root.cleanup)
        self.path = Path(root.name)
        self.options = {"project_dir": root.name, "pio_core_dir": root.name}

    def test_all_board_profiles_and_advertised_frameworks(self):
        for key, record in hw.catalog().items():
            for board, (_, frameworks, _) in record["boards"].items():
                for framework in frameworks:
                    with self.subTest(board=board, framework=framework, key=key):
                        opts = dict(self.options, board=board, framework=framework,
                                    platform_profile="legacy" if key == "legacy" else "current")
                        actual = hw.board_profile(opts, stm=key == "ststm32")
                        self.assertEqual(actual["version"], record["version"])
                        self.assertEqual(actual["framework"], framework)

    def test_reject_unsupported_combinations(self):
        for opts in ({"board": "invented"}, {"board": "nucleo_h563zi", "framework": "stm32cube"},
                     {"board": "nucleo_f411re", "device": "STM32F103C8"}, {"device": "STM32F411RE"}):
            with self.subTest(opts=opts), self.assertRaises(ValueError):
                hw.board_profile(dict(self.options, **opts), stm=True)

    def test_multiple_environments_need_one_selection(self):
        ini = self.path / "platformio.ini"
        ini.write_text("[env]\nplatform = espressif32@9.0.0\nframework = arduino\n"
                       "[env:classic]\nboard=esp32dev\n[env:c6]\nboard=esp32-c6-devkitc-1\nframework=espidf\n")
        with self.assertRaises(ValueError):
            hw.select_project(self.options)
        ini.write_text("[platformio]\ndefault_envs = c6\n" + ini.read_text())
        hw.select_project(self.options)
        self.assertEqual(self.options["environment"], "c6")
        self.assertEqual(self.options["_profile"]["framework"], "espidf")
        with self.assertRaises(ValueError):
            hw.select_project(dict(self.options, board="esp32dev"))
        with self.assertRaises(ValueError):
            hw.select_project(dict(self.options, environment="typo"))

    def test_idf_layout_and_existing_source(self):
        opts = dict(self.options, board="esp32-s3-devkitc-1", framework="espidf")
        self.assertTrue(hw.scaffold(opts)["ok"])
        self.assertIn("REQUIRES freertos", (self.path / "src/CMakeLists.txt").read_text())
        self.assertIn("set(COMPONENTS src __pio_env)", (self.path / "CMakeLists.txt").read_text())
        source = self.path / "src/main.cpp"
        self.assertIn("app_main", source.read_text())
        source.write_text("preserve")
        self.assertTrue(hw.scaffold(opts)["ok"])
        self.assertEqual(source.read_text(), "preserve")

    def test_stm32cube_custom_code_has_no_duplicate_entry_point(self):
        cfg = dict(self.options, board="nucleo_c031c6", framework="stm32cube", content="int main() {}")
        self.assertTrue(hw.scaffold(cfg, stm=True)["ok"])
        self.assertFalse((self.path / "src/main.c").exists())

    def test_isolate_idf_from_windows_vcpkg_and_a_previous_target(self):
        env = {"CMAKE_TOOLCHAIN_FILE": "vcpkg.cmake", "IDF_TARGET": "esp32s3",
               "IDF_PATH": "other-sdk", "PATH": "keep"}
        config = {"_profile": {"framework": "espidf"}}
        self.assertEqual(hw.build_environment(config, env), {"PATH": "keep"})
        self.assertEqual(env["IDF_TARGET"], "esp32s3")
        self.assertIs(hw.build_environment({"_profile": {"framework": "arduino"}}, env), env)

    def test_cache_isolation(self):
        root = str(self.path)
        path = hw.pio_home({"platform_profile": "current"}, root)
        self.assertNotEqual(root, path)
        self.assertEqual(hw.pio_home({"platform_profile": "current"}, path), path)
        self.assertEqual(hw.pio_home({"platform_profile": "legacy"}, root), root)

    def test_managed_core_is_pinned(self):
        fake = mock.Mock(return_value=(True, "PlatformIO Core, version 6.1.18"))
        self.assertFalse(hw.resolve_pio({"platform_profile": "current"}, {}, str(self.path), ["python"], "", fake))
        fake.return_value = True, "PlatformIO Core, version 6.2.0"
        self.assertTrue(hw.resolve_pio({"platform_profile": "current"}, {}, str(self.path), ["python"], "", fake))


class TransportTests(TestCase):
    def test_never_choose_first_or_use_evidence_from_another_port(self):
        probe = {"ports": ["COM1", "COM2"], "boards": {"COM1": ["arduino:avr:nano"], "COM2": ["arduino:avr:uno"]}}
        for port in ("", "COM3", "COM1"):
            with self.subTest(port=port), self.assertRaises(ValueError):
                hw.bind({"port": port, "fqbn": "arduino:avr:uno"}, probe)
        self.assertEqual(hw.bind({"port": "com2", "fqbn": "arduino:avr:uno"}, probe), "COM2")
        with self.assertRaises(ValueError):
            hw.bind({}, {"ports": ["COM4"], "unidentified": True})
        with self.assertRaises(ValueError):
            hw.bind({}, {"ports": []})

    def test_follow_the_original_serial_only(self):
        config = {}
        hw.bind(config, {"ports": ["COM1"], "identities": {"COM1": "A"}})
        with self.assertRaises(ValueError):
            hw.bind(config, {"ports": ["COM1"], "identities": {"COM1": "B"}})
        self.assertEqual(hw.reconnect(config, lambda: {"ports": ["COM1", "COM2"],
                                                       "identities": {"COM1": "B", "COM2": "A"}}), "COM2")
        with self.assertRaises(ValueError):
            hw.reconnect(config, lambda: {"ports": ["COM1", "COM2"], "identities": {"COM1": "A", "COM2": "A"}})

    def test_do_not_repeat_upload_on_bad_monitor(self):
        for output, rc, status in (("", 0, "failed"), ("stale", 0, "failed"), ("build-7", 1, "failed"),
                                   ("build-7", 0, "succeeded")):
            config = {"expected_output": "build-7", "port": "COM5"}
            monitor = mock.Mock(return_value=hw.monitor_result(rc, output, config, 2))
            response = hw.finish_upload({"ok": True, "result": {}}, config,
                                        probe=lambda: {"ports": ["COM5"]}, monitor=monitor)
            monitor.assert_called_once()
            self.assertEqual(response["ok"], status == "succeeded")
            self.assertEqual(hw.statuses("monitor_session", response), dict(
                build_status="succeeded", upload_status="succeeded", verification_status=status))

    def test_monitor_reads_split_utf8_and_closes_port_without_transmitting(self):
        cfg = {"port": "COM5", "expected_output": "señal-7"}
        with mock.patch("serial.Serial") as factory:
            link = factory.return_value.__enter__.return_value
            link.in_waiting = 10
            link.read.side_effect = [b"se\xc3", b"\xb1al-", b"7"]
            result = hw.monitor_serial(cfg, 1, 115200)
            self.assertEqual(result["verification_status"], "succeeded")
            self.assertEqual(result["stdout"], cfg["expected_output"])
            self.assertEqual(link.port, "COM5")
            self.assertFalse(link.dtr or link.rts)
            link.open.assert_called_once_with()
            link.write.assert_not_called()
            factory.return_value.__exit__.assert_called_once()

    def test_monitor_fails_on_silence_disconnect_or_missing_port(self):
        self.assertFalse(hw.monitor_serial({}, 1, 115200)["ok"])
        cfg = {"port": "COM5"}
        with mock.patch("serial.Serial") as factory:
            link = factory.return_value.__enter__.return_value
            link.in_waiting = 0
            link.read.return_value = b""
            with mock.patch.object(hw.time, "monotonic", side_effect=[0, 0.1, 1.1]):
                self.assertFalse(hw.monitor_serial(cfg, 1, 115200)["ok"])
            link.read.side_effect = OSError("unplugged")
            failure = hw.monitor_serial(cfg, 1, 115200)
            self.assertEqual(failure["verification_status"], "failed")
            self.assertIn("unplugged", failure["stderr"])
            self.assertEqual(factory.return_value.__exit__.call_count, 2)

    def test_skipped_upload_is_not_success(self):
        response = hw.outcome(hw.refused("no port"), "succeeded", "skipped", "skipped")
        self.assertFalse(response["ok"])
        self.assertEqual(hw.statuses("scaffold_build_upload", response)["upload_status"], "skipped")
