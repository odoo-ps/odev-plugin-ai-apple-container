"""Load `common/apple_container.py` without odev: only the few odev names it imports are stubbed."""

import importlib.util
import logging
import sys
import types
from pathlib import Path

import pytest


PLUGIN_ROOT = Path(__file__).resolve().parent.parent


def _stub(name: str, **attrs: object) -> types.ModuleType:
    module = types.ModuleType(name)
    module.__dict__.update(attrs)
    sys.modules[name] = module
    return module


class _Sandbox:
    def __init__(self, cli: str = "claude", handler: object = None, **_: object) -> None:
        self.cli = cli
        self.handler = handler
        self.headless = False


@pytest.fixture(scope="session")
def apple_container() -> types.ModuleType:
    _stub("odev")
    _stub("odev.common")
    _stub(
        "odev.common.console", console=types.SimpleNamespace(print=lambda *a, **k: None, confirm=lambda *a, **k: False)
    )
    _stub("odev.common.logging", logging=logging)
    _stub("odev.plugins")
    _stub("odev.plugins.odev_plugin_ai")
    _stub("odev.plugins.odev_plugin_ai.common")
    _stub("odev.plugins.odev_plugin_ai.common.sandbox")
    _stub(
        "odev.plugins.odev_plugin_ai.common.sandbox.base",
        ExecutionSpec=types.SimpleNamespace,
        Sandbox=_Sandbox,
    )
    spec = importlib.util.spec_from_file_location(
        "apple_container_under_test", PLUGIN_ROOT / "common/apple_container.py"
    )
    assert spec is not None
    assert spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@pytest.fixture
def sandbox(apple_container: types.ModuleType):
    return apple_container.AppleContainerSandbox(cli="claude", handler=None)
