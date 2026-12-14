# ODEV - AI Apple Container Sandbox

An [odev](https://github.com/odoo-odev/odev) plugin that runs the AI agents of `odev ai` in a small, isolated Linux
virtual machine on your Mac, using Apple's [`container`](https://github.com/apple/container) tool. It replaces the
default macOS sandbox (Seatbelt) of [odev-plugin-ai](https://github.com/odoo-odev/odev-plugin-ai).

Your home folder, Keychain, `~/.ssh`, `~/.aws` and your local PostgreSQL are not available inside the virtual machine.
The agent only sees the project folders odev gives it and a temporary test database.

## Requirements

- macOS 26 or later, on Apple Silicon
- [odev](https://github.com/odoo-odev/odev/tree/main?tab=readme-ov-file#installation) 4.0.0 or later
- Apple's `container` tool:

  ```bash
  brew install container
  container system kernel set --recommended
  container system start
  ```

## Installation

1. Enable the plugin (this also enables `odev-plugin-ai` if needed):

   ```bash
   odev plugin --enable odoo-ps/odev-plugin-ai-apple-container
   ```

2. Run `odev ai` as usual. The first time, odev asks whether to build the sandbox image
   (`Build it now? This takes several minutes.`). Answer yes. You only do this once.

That's all. From then on, `odev ai` starts the agent in the virtual machine.

If you answer no, odev falls back to Seatbelt for that run and asks again the next time.

## Configuration

Everything works without configuration. To change the behavior, set these environment variables:

| Variable | Default | Effect |
| --- | --- | --- |
| `ODEV_AI_SANDBOX_BACKEND` | `auto` | `auto`: use the virtual machine when it is available, Seatbelt otherwise.<br>`apple-container`: always use the virtual machine, fail if it is not available.<br>`seatbelt`: never use the virtual machine. |
| `ODEV_AI_CONTAINER_CPUS` | `4` | Number of CPUs of the virtual machine |
| `ODEV_AI_CONTAINER_MEMORY` | `4g` | Memory of the virtual machine |
| `ODEV_AI_CONTAINER_IMAGE` | `odev-ai-sandbox:latest` | Image the agent runs in. If you set this, you must build the image yourself. |
| `ODEV_AI_SANDBOX_DEBUG` | unset | Set to `1` to print what the startup script does, when troubleshooting |

## Good to know

- **The first run on an Odoo version is slower.** odev installs that version's Python packages once, then reuses them.
  Odoo 16 and earlier run on Python 3.10, later versions on Python 3.12.
- **The agent can change the package caches.** `~/.cache/uv` and `~/.cache/odev/sandbox-venvs` are shared by all
  sessions, so that packages are installed only once. odev reminds you of this in the warning it shows before each run.
- **Tools built for macOS do not run in the virtual machine.** It runs Linux, so the `odev` command itself, your own
  virtualenvs and IDE integrations are not available there. The agent uses the Python packages odev installs for it.
- **The test database is private to the session.** It is created for the run and removed afterwards, unless you ask
  odev to keep it.

## Rebuilding the image

Rebuild the image after updating this plugin, or to pin the versions of the tools it contains (`uv`, Claude Code,
Codex). From the folder of this plugin, the one that contains the `Dockerfile`:

```bash
container build -t odev-ai-sandbox:latest -f Dockerfile .
container builder stop
```

To pin versions, add `--build-arg UV_VERSION=<version>`, `--build-arg CLAUDE_CODE_VERSION=<version>` or
`--build-arg CODEX_VERSION=<version>` to the first command.

## Troubleshooting

- **odev says it falls back to Seatbelt.** It tells you why. The usual causes are that the `container` tool is not
  installed or not started (`container system start`), or that the image was not built.
- **The build fails because the disk is full.** Reset the builder, then build again:

  ```bash
  container builder stop && container builder delete
  ```

## Development

```bash
python -m pytest tests
```

The tests do not need odev or the `container` tool.

## Uninstall

```bash
odev plugin --disable odoo-ps/odev-plugin-ai-apple-container
```
