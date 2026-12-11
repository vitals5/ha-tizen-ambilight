"""Validation tests for manifests, brand assets, services.yaml, and translations."""

from __future__ import annotations

import ast
import json
import re
from pathlib import Path

import yaml
from homeassistant.helpers import selector

from custom_components.tizen_ambilight.const import (
    CAPTURE_BACKEND_OPTIONS,
    HDR_MODE_TO_OPTION,
    MAP_REVERSE_TO_OPTION,
    PLATFORMS,
    SIGNAL_RANGE_TO_OPTION,
    VALID_ACTIONS,
)

ROOT_DIR = Path(__file__).resolve().parent.parent
INTEGRATION_DIR = ROOT_DIR / "custom_components" / "tizen_ambilight"

RE_TRANSLATION_KEY = re.compile(r"^(?!.+[_-]{2})(?![_-])[a-z0-9-_]+(?<![_-])$")
RE_URL = re.compile(r"https?://|ftp://", re.IGNORECASE)
RE_SINGLE_QUOTED_PLACEHOLDER = re.compile(r"'{\w+}'")

EXPECTED_BRAND_FILES = (
    "icon.png",
    "icon@2x.png",
    "dark_icon.png",
    "dark_icon@2x.png",
    "logo.png",
    "logo@2x.png",
    "dark_logo.png",
    "dark_logo@2x.png",
)


def _collect_key_paths(obj: dict[str, object], prefix: str = "") -> set[str]:
    """Collect all nested key paths from a JSON dictionary."""
    paths: set[str] = set()
    for key, val in obj.items():
        path = f"{prefix}.{key}" if prefix else key
        paths.add(path)
        if isinstance(val, dict):
            paths.update(_collect_key_paths(val, path))
    return paths


def _collect_leaf_strings(obj: dict[str, object], prefix: str = "") -> list[tuple[str, str]]:
    """Collect all leaf string values with their dotted key path."""
    items: list[tuple[str, str]] = []
    for key, val in obj.items():
        path = f"{prefix}.{key}" if prefix else key
        if isinstance(val, dict):
            items.extend(_collect_leaf_strings(val, path))
        elif isinstance(val, str):
            items.append((path, val))
    return items


def _extract_entity_translation_keys(py_path: Path) -> set[str]:
    """Extract literal translation_key values from EntityDescription calls via AST."""
    tree = ast.parse(py_path.read_text(encoding="utf-8"))
    found: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Name):
            if not node.func.id.endswith("Description"):
                continue
            for kw in node.keywords:
                if (
                    kw.arg == "translation_key"
                    and isinstance(kw.value, ast.Constant)
                    and isinstance(kw.value.value, str)
                ):
                    found.add(kw.value.value)
    return found


def _extract_exception_translation_keys(py_path: Path) -> set[str]:
    """Extract literal translation_key values from HA error calls via AST."""
    tree = ast.parse(py_path.read_text(encoding="utf-8"))
    found: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Name):
            if node.func.id not in {"HomeAssistantError", "ServiceValidationError"}:
                continue
            for kw in node.keywords:
                if (
                    kw.arg == "translation_key"
                    and isinstance(kw.value, ast.Constant)
                    and isinstance(kw.value.value, str)
                ):
                    found.add(kw.value.value)
    return found


def test_hacs_manifest_and_brand_assets() -> None:
    """Verify hacs.json, manifest.json ordering, and preserved brand assets."""
    hacs = json.loads((ROOT_DIR / "hacs.json").read_text(encoding="utf-8"))
    assert hacs["name"] == "TizenAmbilight"
    assert hacs["homeassistant"] == "2026.3.0"

    manifest = json.loads((INTEGRATION_DIR / "manifest.json").read_text(encoding="utf-8"))
    keys = list(manifest.keys())
    assert keys[:2] == ["domain", "name"]
    assert keys[2:] == sorted(keys[2:])
    assert manifest["domain"] == "tizen_ambilight"
    assert manifest["config_flow"] is True
    assert manifest["integration_type"] == "device"
    assert manifest["iot_class"] == "local_polling"
    assert manifest["requirements"] == []

    brand_dir = INTEGRATION_DIR / "brand"
    for filename in EXPECTED_BRAND_FILES:
        file_path = brand_dir / filename
        assert file_path.is_file(), f"Missing brand asset: {filename}"
        assert file_path.stat().st_size > 1000


def test_strings_and_translations_sync_and_hygiene() -> None:
    """Verify strings.json == en.json, key parity with de.json, and hassfest rules."""
    strings_raw = (INTEGRATION_DIR / "strings.json").read_text(encoding="utf-8")
    en_raw = (INTEGRATION_DIR / "translations" / "en.json").read_text(encoding="utf-8")
    de_raw = (INTEGRATION_DIR / "translations" / "de.json").read_text(encoding="utf-8")

    assert strings_raw == en_raw

    strings = json.loads(strings_raw)
    en = json.loads(en_raw)
    de = json.loads(de_raw)

    assert _collect_key_paths(strings) == _collect_key_paths(en)
    assert _collect_key_paths(strings) == _collect_key_paths(de)

    # Hassfest data_description subset validation and translation string hygiene
    for lang, payload in (("strings", strings), ("en", en), ("de", de)):
        for flow_section in ("config", "options"):
            for step_name, step_info in payload[flow_section]["step"].items():
                if "data_description" in step_info:
                    assert set(step_info["data_description"]) <= set(step_info["data"]), (
                        lang,
                        flow_section,
                        step_name,
                    )
        for path, text in _collect_leaf_strings(payload):
            assert text == text.strip(), (lang, path)
            assert "<" not in text and ">" not in text, (lang, path)
            assert not RE_URL.search(text), (lang, path)
            assert not RE_SINGLE_QUOTED_PLACEHOLDER.search(text), (lang, path)

        for key in payload["entity"]["select"]:
            assert RE_TRANSLATION_KEY.match(key)

        assert set(payload["entity"]["select"]["map_reverse"]["state"]) == set(
            MAP_REVERSE_TO_OPTION.values()
        )
        assert set(payload["entity"]["select"]["hdr_mode"]["state"]) == set(
            HDR_MODE_TO_OPTION.values()
        )
        assert set(payload["entity"]["select"]["signal_range"]["state"]) == set(
            SIGNAL_RANGE_TO_OPTION.values()
        )
        assert set(payload["entity"]["select"]["capture_backend"]["state"]) == set(
            CAPTURE_BACKEND_OPTIONS
        )
        assert set(payload["selector"]["action"]["options"]) == set(VALID_ACTIONS)


def test_platform_translation_keys_complete() -> None:
    """Ensure every entity and exception translation_key exists in strings.json."""
    strings = json.loads((INTEGRATION_DIR / "strings.json").read_text(encoding="utf-8"))
    entity_strings = strings["entity"]

    for platform in PLATFORMS:
        platform_file = INTEGRATION_DIR / f"{platform.value}.py"
        assert platform_file.is_file()
        code_keys = _extract_entity_translation_keys(platform_file)
        json_keys = set(entity_strings[platform.value].keys())
        assert code_keys == json_keys, (platform.value, code_keys ^ json_keys)

    exception_keys: set[str] = set()
    for py_file in INTEGRATION_DIR.glob("*.py"):
        exception_keys.update(_extract_exception_translation_keys(py_file))
    assert exception_keys <= set(strings["exceptions"].keys())


def test_services_yaml_and_translations() -> None:
    """Validate services.yaml selectors and matching strings.json entries."""
    services = yaml.safe_load((INTEGRATION_DIR / "services.yaml").read_text(encoding="utf-8"))
    strings = json.loads((INTEGRATION_DIR / "strings.json").read_text(encoding="utf-8"))

    assert set(services.keys()) == {"set_config", "send_action"}
    assert set(strings["services"].keys()) == set(services.keys())

    for service_name, service_def in services.items():
        assert "target" not in service_def
        assert "name" not in service_def
        assert "description" not in service_def
        assert set(service_def["fields"].keys()) == set(
            strings["services"][service_name]["fields"].keys()
        )
        for field_name, field_def in service_def["fields"].items():
            assert "selector" in field_def, (service_name, field_name)
            selector.validate_selector(field_def["selector"])
            if "select" in field_def["selector"]:
                sel = field_def["selector"]["select"]
                t_key = sel["translation_key"]
                assert set(sel["options"]) == set(strings["selector"][t_key]["options"].keys())
