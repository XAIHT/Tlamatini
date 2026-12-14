# Tlamatini · Created by Angela López Mendoza · @angelahack1
# Tlamatini Author Banner — do not remove
"""Shared target resolution and outcomes for the standalone hardware agents."""
import configparser
import json
import os
import re
import time
from functools import lru_cache
from pathlib import Path


@lru_cache(maxsize=1)
def catalog():
    return json.loads(Path(__file__).with_name("firmware_boards.json").read_text(encoding="utf-8"))


def value(config, key):
    return str(config.get(key) or "").strip()


def project(config):
    """Read the selected environment. Never silently choose among multiple targets."""
    folder = value(config, "project_dir")
    ini = Path(folder) / "platformio.ini"
    if not folder or not ini.is_file():
        return {}
    parser = configparser.ConfigParser(interpolation=None, inline_comment_prefixes=(";",))
    try:
        parser.read_string(ini.read_text(encoding="utf-8-sig"))
    except (OSError, configparser.Error, UnicodeError) as exc:
        raise ValueError(f"Invalid platformio.ini ({exc})") from exc
    names = [s[4:] for s in parser.sections() if s.startswith("env:")]
    selected = value(config, "environment")
    if not selected and len(names) > 1:
        selected = parser.get("platformio", "default_envs", fallback="").strip()
        if selected not in names:
            raise ValueError("Set environment to one of " + ", ".join(names))
    if selected and selected not in names:
        raise ValueError(f"Unknown project environment {selected}")
    if not names:
        raise ValueError("Missing [env:...] in platformio.ini")
    selected = selected or names[0]
    result = dict(parser["env"]) if "env" in parser else {}
    result.update(parser["env:" + selected])
    result["environment"] = selected
    return result


def board_profile(config, stm=False):
    """Use the installed manifest for its exact version, then the shipped snapshot."""
    project_data = project(config)
    board = project_data.get("board") or value(config, "board")
    requested = value(config, "board")
    if requested and board != requested:
        raise ValueError(f"Requested {requested} but the project targets {board}")
    if not re.fullmatch(r"[a-zA-Z0-9_-]+", board):
        raise ValueError("Specify the exact PlatformIO board ID")
    plat = project_data.get("platform", "")
    platform, _, version = plat.partition("@")
    platform = platform.split("/")[-1].strip()
    version = version.strip()
    allowed = ("ststm32",) if stm else ("espressif32", "espressif8266")
    if platform and platform not in allowed:
        raise ValueError(f"Unexpected platform {plat} for {board}")
    legacy = value(config, "platform_profile") == "legacy"
    if legacy and not project_data and not stm and board not in catalog()["espressif8266"]["boards"]:
        platform, version = "espressif32", "7.0.1"
    core = value(config, "pio_core_dir") or os.getenv("PLATFORMIO_CORE_DIR")
    for name in ([platform] if platform else allowed):
        record = catalog()[name]
        wanted = version or record["version"]
        row = None
        if core:
            root = Path(core) / "platforms" / name
            manifest = root / "boards" / (board + ".json")
            if manifest.is_file() and (root / "platform.json").is_file():
                installed = json.loads((root / "platform.json").read_text(encoding="utf-8"))["version"]
                if installed == wanted or (project_data and not version):
                    definition = json.loads(manifest.read_text(encoding="utf-8"))
                    row = [definition["build"]["mcu"], definition["frameworks"],
                           definition.get("upload", {}).get("protocol", "")]
                    wanted = installed
        if row is None and wanted == record["version"]:
            row = record["boards"].get(board)
        if row is None and name == "espressif32" and wanted == "7.0.1":
            row = catalog()["legacy"]["boards"].get(board)
        if row:
            break
    else:
        raise ValueError(f"Unknown board or platform version for {board} on {'/'.join(allowed)}")
    mcu, frameworks, protocol = row
    device = value(config, "device").lower()
    if stm and device and (len(device) < 10 or not mcu.lower().startswith(device)):
        raise ValueError(f"Device {device} conflicts with {board} ({mcu})")
    framework = project_data.get("framework") or value(config, "framework") or "arduino"
    if framework not in frameworks:
        raise ValueError(f"{board} does not support {framework}. Choose {', '.join(frameworks)}")
    return dict(board=board, platform=name, version=wanted, framework=framework,
                mcu=mcu, protocol=project_data.get("upload_protocol", protocol),
                environment=project_data.get("environment") or value(config, "environment") or board)


def serial_target(config, probe):
    """Resolve one port, matching board evidence on that same port only."""
    if probe.get("ota"):
        return value(config, "port")
    if not probe.get("cli_ok", True):
        raise ValueError("Cannot enumerate serial devices")
    ports = list(dict.fromkeys(probe.get("ports", [])))
    requested = value(config, "port")
    if requested:
        ports = [p for p in ports if p == requested or
                 (requested.upper().startswith("COM") and requested.upper() == p.upper())]
    if not ports:
        raise ValueError(f"Serial port {requested or '(auto)'} is unavailable")
    if len(ports) != 1:
        raise ValueError("Select a port explicitly. Available ports: " + ", ".join(ports))
    port = ports[0]
    matches = probe.get("boards", {}).get(port, [])
    fqbn = ":".join(value(config, "fqbn").split(":")[:3])
    if fqbn and matches and fqbn not in {":".join(x.split(":")[:3]) for x in matches}:
        raise ValueError(f"{port} reports {', '.join(matches)}, requested {fqbn}")
    if not requested and not matches and probe.get("unidentified", False):
        raise ValueError(f"Unidentified adapter on {port}. Confirm the port explicitly")
    return port


def bind(config, probe):
    port = serial_target(config, probe)
    identity = probe.get("identities", {}).get(port)
    previous = config.get("_hardware_serial")
    if previous and previous != identity:
        raise ValueError(f"The device on {port} changed")
    config["port"] = port
    config["_hardware_serial"] = identity
    return port


def reconnect(config, probe):
    """Follow a USB port change only with one matching serial number."""
    identity = config.get("_hardware_serial")
    for attempt in range(7):
        info = probe()
        if identity:
            matches = [p for p, serial in info.get("identities", {}).items() if serial == identity]
            if len(matches) == 1:
                config["port"] = matches[0]
            elif len(matches) > 1:
                raise ValueError("Multiple devices report the same USB serial number")
        try:
            return bind(config, info)
        except ValueError:
            if attempt == 6:
                raise
            time.sleep(0.25)


def refused(reason, stage="preflight"):
    return {"ok": False, "tool": stage, "result": {
        "ok": False, "stage": stage, "returncode": 1, "error": str(reason)}}


def monitor_serial(config, seconds, baud):
    """Read only device bytes. PlatformIO's interactive monitor rejects redirected stdin."""
    port = value(config, "port")
    if not port:
        return monitor_result(1, "", config, seconds) | {"stderr": "Select a serial port"}
    expected = value(config, "expected_output").encode("utf-8")
    tail = bytearray()
    try:
        import serial

        # Set both line states before opening the port. Do not pulse the board's reset pin.
        with serial.Serial(port=None, baudrate=baud, timeout=0.1) as link:
            link.dtr = link.rts = False
            link.port = port
            link.open()
            deadline = time.monotonic() + seconds
            while time.monotonic() < deadline:
                chunk = link.read(min(4096, link.in_waiting or 1))
                if not chunk:
                    continue
                tail.extend(chunk)
                if expected and expected in tail:
                    break
                # Keep bounded memory even when the device sends no line terminators.
                del tail[:-max(65536, len(expected))]
    except (ImportError, OSError, ValueError) as exc:
        return monitor_result(1, "", config, seconds) | {"stderr": f"Cannot read {port}: {exc}"}
    return monitor_result(0, tail.decode("utf-8", errors="replace"), config, seconds)


def monitor_result(proc_rc, output, config, seconds):
    expected = value(config, "expected_output")
    ok = proc_rc in (0, None) and bool(output.strip()) and (not expected or expected in output)
    error = "Monitor failed" if proc_rc else (
        "Expected device output was not observed" if expected else "No device output received")
    return dict(ok=ok, returncode=0 if ok else proc_rc or 1, port=value(config, "port"),
                monitor_seconds=seconds, stdout=output, stderr="" if ok else error,
                verification_status=("succeeded" if expected else "observed") if ok else "failed")


def statuses(action, envelope):
    """Independent status columns, also used by chat and the Parametrizer."""
    result = envelope.get("result") or {}
    stage = result.get("stage", "")
    status = "succeeded" if envelope.get("ok") else "failed"
    build = upload = verification = "unrequested"
    composite = action.startswith("scaffold_") and action != "scaffold_template"
    writes = composite or action in ("monitor_session", "upload", "flash", "build_and_flash",
                                     "build_and_upload", "run")
    if writes:
        upload = status
        if stage in ("upload_skipped", "flash_skipped", "build", "compile", "preflight",
                     "create_project", "new_config", "write_source", "config", "core_install"):
            upload = "skipped"
        if stage in ("upload_skipped", "flash_skipped"):
            build = "succeeded"
        if stage in ("build", "compile"):
            build = "failed"
        if stage == "verify":
            upload = "succeeded"
            verification = status
        if "upload_returncode" in result and result["upload_returncode"] == 0:
            upload = "succeeded"
    if action in ("build", "compile"):
        build = "skipped" if stage in ("preflight", "core_install") else status
    if action in ("monitor", "logs"):
        verification = "observed" if envelope.get("ok") else "failed"
    return {key: result.get(key, fallback) for key, fallback in (
        ("build_status", build), ("upload_status", upload), ("verification_status", verification))}


def outcome(envelope, build, upload, verification="unrequested"):
    result = envelope["result"]
    result.update(build_status=build, upload_status=upload, verification_status=verification)
    if "failed" in (build, upload, verification) or upload == "skipped":
        result["ok"] = envelope["ok"] = False
        result["returncode"] = result.get("returncode") or 1
    return envelope


def pio_identities(devices):
    serials = {}
    for dev in devices if isinstance(devices, list) else []:
        if isinstance(dev, dict) and dev.get("port"):
            serial = re.search(r"(?:SER|SNR)=([^\s]+)", dev.get("hwid") or "", re.I)
            if serial:
                serials[dev["port"]] = serial.group(1)
    return serials


def check_serial(report, config):
    info = report.get("serial") or {}
    if info.get("present"):
        try:
            report["selected_port"] = serial_target(config, info)
        except ValueError as exc:
            report["fatals"].append(str(exc))


def finish_upload(result, config, *, probe, monitor):
    """The uploader has returned. Never retry a write when verification fails."""
    data = result["result"]
    data["port"] = value(config, "port")
    if not result["ok"]:
        return outcome(result, data.get("build_status", "unknown"), "failed")
    data["stage"] = "upload"
    if not monitor and value(config, "expected_output"):
        data["error"] = "An output check requires a monitor"
        return outcome(result, data.get("build_status", "succeeded"), "succeeded", "failed")
    if not monitor:
        return outcome(result, data.get("build_status", "succeeded"), "succeeded")
    data["upload_returncode"] = 0
    try:
        data["monitor_port"] = reconnect(config, probe)
        observation = monitor()
    except (OSError, ValueError) as exc:
        observation = {"ok": False, "error": str(exc)}
    data["stage"] = "verify"
    data["stdout"] = "\n".join(filter(None, [data.get("stdout"), observation.get("stdout")]))
    expected = value(config, "expected_output")
    text = observation.get("stdout") or ""
    valid = observation.get("ok") and text.strip() and (not expected or expected in text)
    if not valid:
        data["error"] = observation.get("error") or observation.get("stderr") or "Device output missing"
    return outcome(result, data.get("build_status", "succeeded"), "succeeded",
                   ("succeeded" if expected else "observed") if valid else "failed")


def scaffold(config, *, stm=False):
    """Generate only new projects. Existing source, dependencies and .ini files stay intact."""
    folder = value(config, "project_dir")
    if not folder:
        return {"ok": False, "error": "Set project_dir"}
    path = Path(folder)
    ini = path / "platformio.ini"
    if ini.exists():
        return {"ok": True, "returncode": 0, "project_dir": folder,
                "stdout": f"PlatformIO project already exists at {folder} (left untouched)."}
    try:
        profile = board_profile(config, stm)
        env = profile["environment"]
        if not re.fullmatch(r"[\w.-]+", env):
            raise ValueError("Invalid PlatformIO environment")
        framework = profile["framework"]
        platform = profile["platform"]
        board = profile["board"]
        spec = f"{platform}@{profile['version']}"
        source = path / "src"
        source.mkdir(exist_ok=True, parents=True)
        files = {}
        if not any(f.suffix.lower() in (".cpp", ".ino", ".c", ".cc") for f in source.rglob("*")):
            if framework == "espidf":
                files["src/main.cpp"] = IDF_MAIN
                files["CMakeLists.txt"] = (
                    'cmake_minimum_required(VERSION 3.16)\n'
                    '# Limit linker inputs to the app, PlatformIO and their dependencies.\n'
                    'set(COMPONENTS src __pio_env)\n'
                    'include($ENV{IDF_PATH}/tools/cmake/project.cmake)\nproject(tlamatini)\n')
                files["src/CMakeLists.txt"] = 'idf_component_register(SRCS "main.cpp" INCLUDE_DIRS "." REQUIRES freertos)\n'
            elif framework == "arduino":
                files["src/main.cpp"] = ARDUINO_MAIN
            elif framework == "stm32cube" and not value(config, "content"):
                family = profile["mcu"][:7]
                files["src/main.c"] = (f'#include "{family}xx_hal.h"\n'
                                       'int main(void) { HAL_Init(); for (;;) { HAL_Delay(1000); } }\n')
            elif not value(config, "content"):
                raise ValueError(f"Supply source content for {framework}")
        if any((path / name).exists() for name in files):
            raise ValueError("An existing source or build file would be overwritten")
        cfg = (f"[env:{env}]\nplatform = {spec}\nboard = {board}\nframework = {framework}\n"
               "monitor_speed = 115200\n")
        if board == "esp32dev" and framework == "arduino":
            cfg += "build_flags = -DBLINK_LED_PIN=2\n"
        if stm and profile["protocol"] == "stlink":
            cfg += "upload_protocol = stlink\n"
        files["platformio.ini"] = cfg
        for name, content in files.items():
            with (path / name).open("x", encoding="utf-8") as stream:
                stream.write(content)
        return {"ok": True, "returncode": 0, "project_dir": folder, "board": board,
                "stdout": f"Scaffolded {board} ({spec}, {framework}) at {folder}"}
    except (OSError, ValueError) as exc:
        return {"ok": False, "returncode": 1, "error": str(exc)}


ARDUINO_MAIN = """// Tlamatini · Angela López Mendoza
#include <Arduino.h>
#if !defined(BLINK_LED_PIN) && defined(LED_BUILTIN)
#define BLINK_LED_PIN LED_BUILTIN
#endif
void setup() {
    Serial.begin(115200);
#ifdef BLINK_LED_PIN
    pinMode(BLINK_LED_PIN, OUTPUT);
#endif
}
void loop() {
    static bool on = false;
    on = !on;
#ifdef BLINK_LED_PIN
    digitalWrite(BLINK_LED_PIN, on);
#endif
    Serial.println("Tlamatini heartbeat " __DATE__ " " __TIME__);
    delay(500);
}
"""

IDF_MAIN = """// Tlamatini · Angela López Mendoza
#include <stdio.h>
#include "freertos/FreeRTOS.h"
#include "freertos/task.h"
extern "C" void app_main(void) {
    for (;;) {
        puts("Tlamatini heartbeat " __DATE__ " " __TIME__);
        vTaskDelay(pdMS_TO_TICKS(500));
    }
}
"""


def pio_home(config, default):
    """Keep current packages independent of an existing 6.1/7.x workspace."""
    root = value(config, "pio_core_dir") or default
    profile = value(config, "platform_profile")
    # Long Windows paths can exceed the legacy Xtensa compiler command-line limit.
    if profile == "current" and Path(root).name != "p62":
        return str(Path(root) / "p62")
    return root


def resolve_pio(config, env, root, python, penv, version):
    current = value(config, "platform_profile") == "current"
    managed = str(Path(root) / "python-packages")
    if os.path.isdir(managed) and managed not in env.get("PYTHONPATH", "").split(os.pathsep):
        env["PYTHONPATH"] = os.pathsep.join(filter(None, [managed, env.get("PYTHONPATH")]))
    module = list(python) + ["-m", "platformio"]
    candidates = [module] if current else []
    explicit = value(config, "pio_executable")
    if explicit:
        candidates.append([explicit])
    if os.path.isfile(penv):
        candidates.append([penv])
    candidates += [["pio"], ["platformio"]]
    if not current:
        candidates.append(module)
    for command in candidates:
        ok, found = version(command, env)
        if ok and (not current or re.search(r"\b6\.2\.0\b", found)):
            config["_toolchain"] = " ".join(command) + " · " + found.strip() + " · " + root
            return command
    return []


def bootstrap_pio(config, env, root, python, resolve, run, version, allow_pip):
    report = {"steps": [], "core_dir": root}
    cmd = resolve(config, env, root, python)
    if not cmd and allow_pip:
        dest = str(Path(root) / "python-packages")
        args = list(python) + ["-m", "pip", "install", "--disable-pip-version-check",
                               "--target", dest, "--upgrade", "platformio==6.2.0"]
        rc, _, err = run(args, env=env, timeout=900)
        report["steps"].append(("pip-install", {"ok": rc == 0, "returncode": rc, "stderr": err[-800:]}))
        if rc == 0:
            cmd = resolve(config, env, root, python)
    ok, ver = version(cmd, env) if cmd else (False, "")
    report["steps"].append(("validate", {"ok": ok, "version": ver, "pio": cmd}))
    report["ok"] = ok
    return cmd, report, ok



def select_project(config, *, stm=False):
    """Bind the very same environment for compilation and upload."""
    if project(config):
        profile = board_profile(config, stm)
        config["environment"] = profile["environment"]
        config["_profile"] = profile


def build_environment(config, env):
    """ESP-IDF selects its cross compiler from the board, independent of host CMake."""
    if config.get("_profile", {}).get("framework") != "espidf":
        return env
    inherited = {"CMAKE_TOOLCHAIN_FILE", "IDF_TARGET", "IDF_PATH", "IDF_PYTHON_ENV_PATH"}
    return {key: value for key, value in env.items() if key.upper() not in inherited}


def platform_receipt(config, result):
    """Keep the resolved board and package information from PlatformIO build output."""
    profile = config.get("_profile")
    if not profile:
        return
    lines = result.get("stdout", "").splitlines()
    packages = [line.strip() for line in lines if re.match(r"^\s*[-|+\x60 ]+\s*[\w.-]+.* @ \S+", line)]
    result["profile"] = dict(profile, core=config.get("_toolchain", ""), packages=packages)
    summary = " · ".join(str(profile[key]) for key in (
        "environment", "board", "mcu", "platform", "version", "framework", "protocol"))
    result["stdout"] = "Target: " + summary + "\n" + result.get("stdout", "")
