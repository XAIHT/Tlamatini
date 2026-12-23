<!-- Tlamatini Author Banner — Angela López Mendoza · @angelahack1 -->
# Firmware development with Tlamatini 2.3.0

[Release notes](changes/2026-12-14-v2.2.0.md) · [Catalog](agent-coverage.md)

## From board selection to first output

1. Read the board and MCU markings. In chat, try “Create an Arduino project for nucleo_f411re, compile it and stop before flashing.” In a flow, use one agent per action and pass the same project path between steps.
2. Run `validate` to inspect the environment. Choose a row below, create the project and build with the board disconnected. The first build may download tools. Keep the log and check the firmware artifact.
3. For USB, identify the board with `device_list` or the vendor utility. Set `port` before uploading. Resolve multiple ports, a conflicting board or a missing port before retrying. On STM32 the serial port carries monitor output. The SWD programmer is checked separately.
4. Print a unique build identifier at regular intervals. Set `expected_output` to that literal and select `monitor_session` or the agent’s combined action. After reset check again with `monitor` or `logs`. A generic message could come from older firmware.

## Example settings

| Agent | Board and environment | Actions without writing to the board |
|---|---|---|
| Arduiner | `fqbn=arduino:avr:uno`, `core_version=1.8.8` | `sketch_path` → `create_project` → `build` |
| ESP32er | `board=esp32dev`, `framework=arduino` | `project_dir` → `create_project` → `build` |
| ESP32er | `esp32-s3-devkitc-1`, `esp32-c6-devkitc-1` · `framework=espidf` | `create_project` → `build` |
| ESP32er | `d1_mini` · `espressif8266@4.2.1` · `arduino` | `create_project` → `build` |
| STM32er | `stm32_backend=platformio` · `nucleo_f411re`, `nucleo_h563zi` · `arduino` | `create_project` → `build` |
| STM32er | `nucleo_c031c6` · `arduino` / `stm32cube` | `create_project` → `build` |
| ESPHomer | `platform=esp32` · `board=esp32-c6-devkitc-1` · `framework=esp-idf` | `config_path` → `new_config` → `config` → `compile` |

## Compatibility and configuration

- **PlatformIO**. The `current` profile separates Core 6.2.0 from earlier installations. New projects pin the board platform. ESP32 uses espressif32 9.0.0 or 7.0.1 with `platform_profile=legacy`. Use `configured` for your own tools. STM32 uses ststm32 20.1.0. Keep an existing project’s platformio.ini. Set `environment` if multiple environments have no single default. Use `pkg_list` and keep compiler and library versions with the project.
- **STM32**. A chip model alone cannot determine a board layout. H563ZI lists Arduino in the bundled catalog. For STM32Cube choose a board listing that framework. The HAL example has no serial output. PlatformIO flashing requires `upload_protocol = stlink` and one probe confirmed by STM32CubeProgrammer. Check the physical connection to the target MCU. The MCP template is specific to STM32F407VG.
- **Arduino**. Managed installations use Arduino CLI 1.6.0. The AVR example targets classic Uno. Choose the correct FQBN and core for other boards. Pin libraries with `lib_spec` and retain board options and programmer settings. Preserve cores required by other projects.
- **ESPHome 2026.11.3**. Keep `use_secrets=true`. Edit Wi-Fi settings locally in secrets.yaml. Use a separate random base64-encoded 32-byte key per device for API and OTA encryption. Keep that file private. If an existing file lacks keys, add the requested entries or choose another folder. Use esp-idf for C2, C5, C6, C61, H2 and P4. Check that the board has Wi-Fi and the GPIO matches the LED. First flash by USB, then supply the device address explicitly for OTA.

For ESP-IDF, ESP32er isolates the build from host CMake and vcpkg settings. If the project has a cached compiler from another environment, use a fresh build directory. New ESP-IDF projects build the application, the PlatformIO environment and their dependencies to keep the Windows link command short. List additional components in `REQUIRES` in `src/CMakeLists.txt`.

On Windows, choose a short `pio_core_dir` path if legacy Xtensa reports `CreateProcess`. Long include paths can exhaust the compiler command line.

ESP32er and the PlatformIO backend of STM32er read directly with pySerial. Select the USB port even when Windows also lists Bluetooth ports. Match `baud` to the firmware. The monitor waits up to `monitor_seconds`, returns early on `expected_output` and releases the port. Monitoring alone does not upload firmware.

## Flow decisions

Read all three fields before continuing. `build_status` covers compilation, `upload_status` covers transfer and `verification_status` covers device output. `succeeded` confirms the requested step. `observed` means text arrived without a required match. `skipped` denotes an omitted step and `unrequested` a step outside this action. If upload succeeded but verification returned `failed`, inspect the port, speed and `monitor_seconds` before reading again. Avoid retrying a write automatically. A port change is followed only with a unique USB serial number.

The actions `scaffold_build_upload`, `scaffold_build_flash` and `scaffold_compile_upload` include a write when a valid target is available. For compilation alone, use the table. The catalog describes declared support. Physical verification remains necessary.

PlatformIO test can flash the board. Confirm the test port and, for STM32, the probe. The local suite below uses simulated devices.

## References and tests

[PlatformIO ESP32](https://github.com/platformio/platform-espressif32/releases/tag/v9.0.0) · [STM32](https://github.com/platformio/platform-ststm32/releases/tag/v20.1.0) · [Arduino CLI](https://github.com/arduino/arduino-cli/releases/tag/v1.6.0) · [ESPHome](https://esphome.io/components/esp32/) · [OTA](https://esphome.io/components/ota/esphome/)

Isolated tests in a visible console — `python scripts/check_firmware_projects.py`.
