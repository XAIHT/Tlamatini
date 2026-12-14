# Tlamatini Author Banner — Created by Angela López Mendoza · @angelahack1
"""Export the installed agent contracts for standalone planning/monitoring agents.

Only field names and types are exported. Local template values (credentials,
paths, prompts, recipients) are never copied into the knowledge catalog.
"""
from __future__ import annotations

import json
import re
import shutil
from pathlib import Path

import yaml

from .agent_contracts import get_agent_contracts
from .agent_paths import get_agents_root


KNOWLEDGE_AGENTS = {"flowcreator", "flowhypervisor", "parametrizer"}


def config_schema(value, path=()):
    # Keyed YAML uses numeric IDs while public templates carry string
    # placeholders. Both are supported by the agents, so installing keys must
    # not change the generated flow contract or invalidate a saved definition.
    if path in {("telegram", "api_id"), ("whatsapp", "phone_number_id")}:
        return "str|int"
    if isinstance(value, dict):
        return {str(key): config_schema(item, (*path, str(key))) for key, item in value.items()}
    if isinstance(value, list):
        return "list"
    if value is None:
        return "nullable"
    if isinstance(value, bool):
        return "bool"
    if isinstance(value, int):
        return "int"
    if isinstance(value, float):
        return "number"
    return "str"


def build_catalog():
    root = get_agents_root()
    fallback_path = root / "flowcreator" / "flow_catalog.json"
    fallback = json.loads(fallback_path.read_text(encoding="utf-8")) if fallback_path.exists() else {"agents": {}}
    descriptions = {}
    for parent in root.parents:
        path = parent / "agents_descriptions.md"
        if path.is_file():
            for line in path.read_text(encoding="utf-8").splitlines():
                match = re.match(r"\| \*\*(.*?)\*\* \| (.*?) \|", line)
                if match:
                    descriptions["exact:" + match[1].strip().lower()] = match[2]
                    descriptions[re.sub(r"[^a-z0-9]", "", match[1].lower())] = match[2]
            break
    agents = {}
    contracts = get_agent_contracts()
    for folder in sorted(root.iterdir()):
        name = folder.name
        if name == "kyber_keygen":
            # A previous installation may have left the retired template behind.
            continue
        if not (folder / f"{name}.py").is_file() or not (folder / "config.yaml").is_file():
            continue
        contract = contracts[name]
        config = yaml.safe_load((folder / "config.yaml").read_text(encoding="utf-8")) or {}
        if not isinstance(config, dict):
            raise ValueError(f"{name}: config.yaml must be a mapping")
        purpose = descriptions.get("exact:" + contract.display_name.strip().lower())
        purpose = purpose or descriptions.get(re.sub(r"[^a-z0-9]", "", contract.display_name.lower()))
        purpose = purpose or fallback["agents"].get(name, {}).get("purpose", contract.display_name)
        schema = config_schema(config)
        # Canvas-managed connections may be absent from a minimal template.
        for field in sorted(set(contract.input_field_by_slot.values()) | set(contract.output_field_by_slot.values())):
            schema.setdefault(field, "str" if field in {"source_agent", "target_agent", "source_agent_1", "source_agent_2"} else "list")
        if name == "mouser":
            for field in ("ini_posx", "ini_posy", "end_posx", "end_posy"):
                schema[field] = "number"  # normalized coordinates are fractional
        agents[name] = {
            "display_name": contract.display_name,
            "aliases": list(contract.normalized_aliases),
            "purpose": purpose,
            "config_schema": schema,
            "output_fields": list(contract.parametrizer_fields),
            "output_slots": {str(k): v for k, v in contract.output_field_by_slot.items()},
            "input_slots": {str(k): v for k, v in contract.input_field_by_slot.items()},
            "connection_fields": list(contract.connection_fields),
            **{key: getattr(contract, key) for key in (
                "no_input", "no_output", "singleton", "long_running", "never_starts_targets", "special"
            )},
        }
    return {"schema_version": 1, "agents": agents}


def write_runtime_knowledge(destination, agent_type):
    """Refresh both new and existing pool/isolated runtimes before execution."""
    destination = Path(destination)
    # In PyInstaller this module's __file__ is inside _internal, while agent
    # templates live beside the executable. Import compiled application code;
    # never assume its source file exists beside a frozen module.
    if __package__ and '.' in __package__:
        from ..agents.model_settings import AGENTS as MODEL_AGENTS
    else:
        # The offline catalog exporter loads services as a standalone package.
        import importlib.util
        registry_path = get_agents_root() / 'model_settings.py'
        spec = importlib.util.spec_from_file_location('runtime_model_settings', registry_path)
        registry = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(registry)
        MODEL_AGENTS = registry.AGENTS
    if agent_type in MODEL_AGENTS:
        source = get_agents_root() / 'model_settings.py'
        target = destination / 'model_settings.py'
        destination.mkdir(parents=True, exist_ok=True)
        if source.resolve() != target.resolve():
            shutil.copy2(source, target)
    if agent_type in {'image_interpreter', 'video_analyzer'}:
        source = get_agents_root() / 'visual_errors.py'
        target = destination / 'visual_errors.py'
        destination.mkdir(parents=True, exist_ok=True)
        if source.resolve() != target.resolve():
            shutil.copy2(source, target)
    if agent_type in {"esp32er", "stm32er", "arduiner", "esphomer"}:
        destination.mkdir(parents=True, exist_ok=True)
        for filename in ("tlamatini_hardware.py", "firmware_boards.json"):
            source = get_agents_root() / filename
            target = destination / filename
            if source.resolve() != target.resolve():
                shutil.copy2(source, target)
    # A main-script-only refresh must also carry its new local dependencies.
    helpers = {"mouser": ("mouser_coordinates.py",), "keyboarder": ("keyboarder_input.py",),
               "flowcreator": ("result_to_flw.py",),
               "video_analyzer": ("video_content.py", "video_fetch.py")}
    if agent_type in {"kyberkeygen", "kyberencryptor", "kyberdecryptor",
                      "kybersigner", "kyberverifsign", "kybercertissuer"}:
        helpers[agent_type] = ("pqc_backend.py",)
    for filename in helpers.get(agent_type, ()):
        source = get_agents_root() / agent_type / filename
        target = destination / filename
        destination.mkdir(parents=True, exist_ok=True)
        if source.resolve() != target.resolve():
            shutil.copy2(source, target)
    if agent_type not in KNOWLEDGE_AGENTS:
        return
    destination.mkdir(parents=True, exist_ok=True)
    source = get_agents_root() / "flowcreator" / "flow_knowledge.py"
    target = destination / source.name
    if source.resolve() != target.resolve():
        shutil.copy2(source, target)
    catalog = build_catalog()
    (destination / "flow_catalog.json").write_text(
        json.dumps(catalog, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    # Existing pool folders must receive corrected instructions as well.
    guide_name = {"flowcreator": "agentic_skill.md", "flowhypervisor": "monitoring-prompt.pmt"}.get(agent_type)
    if guide_name:
        source = get_agents_root() / agent_type / guide_name
        target = destination / guide_name
        if source.resolve() != target.resolve():
            shutil.copy2(source, target)
