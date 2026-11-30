"""vercel.json: guards the deployment shape so it cannot rot unnoticed."""

import importlib
import json
import re
from pathlib import Path
from typing import Any

import pytest

ROOT = Path(__file__).resolve().parent.parent.parent
CONFIG: dict[str, Any] = json.loads((ROOT / "vercel.json").read_text())
SERVICES: dict[str, Any] = CONFIG["services"]
REWRITES: list[dict[str, Any]] = CONFIG["rewrites"]


def test_only_services_mode_keys_at_the_top_level() -> None:
    # Build and runtime keys must live inside a service, not here.
    assert set(CONFIG) <= {"$schema", "services", "rewrites", "redirects", "headers"}


@pytest.mark.parametrize("name", SERVICES)
def test_each_service_root_is_a_directory(name: str) -> None:
    assert (ROOT / SERVICES[name]["root"]).is_dir()


def test_python_entrypoint_is_an_importable_asgi_app() -> None:
    entrypoints = [s["entrypoint"] for s in SERVICES.values() if "entrypoint" in s]
    assert entrypoints, "the Python service needs an entrypoint"
    for entrypoint in entrypoints:
        module, _, attribute = entrypoint.partition(":")
        assert re.fullmatch(r"[\w.]+", module) and attribute.isidentifier()
        assert callable(getattr(importlib.import_module(module), attribute))


def test_every_rewrite_targets_a_defined_service() -> None:
    for rewrite in REWRITES:
        assert rewrite["destination"]["service"] in SERVICES


def test_api_is_routed_before_the_catch_all() -> None:
    sources = [r["source"] for r in REWRITES]
    assert sources[-1] == "/(.*)"  # most specific first, catch-all last
    assert sources.index("/api/(.*)") < sources.index("/(.*)")


def test_the_ui_is_public_and_not_the_api_catch_all() -> None:
    by_source = {r["source"]: r["destination"]["service"] for r in REWRITES}
    assert SERVICES[by_source["/(.*)"]].get("framework") == "vite"
    assert "entrypoint" in SERVICES[by_source["/api/(.*)"]]


def test_bindings_are_complete_and_point_at_real_services() -> None:
    for caller, service in SERVICES.items():
        for binding in service.get("bindings", []):
            assert set(binding) == {"type", "service", "format", "env"}
            assert (binding["type"], binding["format"]) == ("service", "url")
            assert binding["service"] in SERVICES and binding["service"] != caller
