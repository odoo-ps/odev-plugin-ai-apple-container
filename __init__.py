"""odev-plugin-ai-apple-container: run `odev ai` agents inside Apple `container` microVMs.

On load, wraps `get_sandbox_class()` from `odev-plugin-ai` so that on macOS the
`AppleContainerSandbox` backend is picked instead of `SeatbeltSandbox`.
`odev-plugin-ai` itself is left untouched: `AgentCLI` calls `get_sandbox()`, which
looks `get_sandbox_class` up in its module globals at call time, so replacing that
global is enough there. `AICommandMixin` imports the function by name instead, so
its reference is replaced too, to have the up-front support check validate the
backend that will actually run.

Backend selection is controlled by `ODEV_AI_SANDBOX_BACKEND`:
- `auto` (default): Apple container when the CLI, its API server and the sandbox
  image are available, Seatbelt otherwise (with a warning saying why);
- `apple-container`: always Apple container, fail if unavailable;
- `seatbelt`: keep the stock `odev-plugin-ai` behavior.
"""

import os
import sys


BACKEND_ENV_VAR = "ODEV_AI_SANDBOX_BACKEND"
BACKENDS = ("auto", "apple-container", "seatbelt")


def _install() -> None:
    try:
        from odev.common.logging import logging  # noqa: PLC0415 - only importable once odev is loaded

        from odev.plugins.odev_plugin_ai.common import sandbox as ai_sandbox  # noqa: PLC0415 - registered by the plugin loader
    except ImportError:
        # odev is not installed: this file is being imported outside of it, as pytest does when it
        # collects tests/ - this plugin's own __init__.py makes the whole repository look like a
        # package to pytest, which is loaded before the test modules are reached. Nothing to wrap.
        return

    logger = logging.getLogger(__name__)
    original_get_sandbox_class = ai_sandbox.get_sandbox_class

    if getattr(original_get_sandbox_class, "_apple_container_wrapped", False):
        return

    def get_sandbox_class() -> type[ai_sandbox.Sandbox]:
        backend = os.environ.get(BACKEND_ENV_VAR, "auto").strip().lower()

        if backend not in BACKENDS:
            raise RuntimeError(f"{BACKEND_ENV_VAR} must be one of {', '.join(BACKENDS)}, got {backend!r}.")

        if sys.platform != "darwin" or backend == "seatbelt":
            return original_get_sandbox_class()

        from .common.apple_container import AppleContainerSandbox  # noqa: PLC0415

        supported, message = AppleContainerSandbox.check_support()

        if supported:
            return AppleContainerSandbox

        if backend == "apple-container":
            raise RuntimeError(f"Apple container sandbox unavailable: {message}")

        logger.warning(f"Apple container sandbox unavailable, falling back to Seatbelt.\n{message}")
        return original_get_sandbox_class()

    get_sandbox_class._apple_container_wrapped = True  # type: ignore[attr-defined]
    ai_sandbox.get_sandbox_class = get_sandbox_class

    # `from ...sandbox import get_sandbox_class` binds the original function in the importing
    # module. If the mixin is already loaded, point it to the wrapper; if not, it will import
    # the wrapper from `ai_sandbox` when it is loaded.
    mixins = sys.modules.get("odev.plugins.odev_plugin_ai.common.mixins")
    if mixins is not None and getattr(mixins, "get_sandbox_class", None) is original_get_sandbox_class:
        mixins.get_sandbox_class = get_sandbox_class  # type: ignore[attr-defined]


# Nothing to do inside the sandbox itself: the agent never starts a nested sandbox.
if os.environ.get("AI_SANDBOX") != "1":
    _install()
