# Deeper SmartTunnel Manager

![Project icon](assets/logo.svg)

**Local control. Smart routing.**

Independent, open-source Home Assistant custom integration for local management of Deeper Connect devices running AtomOS. This repository is currently at the planning/bootstrap stage; no installable integration or verified firmware compatibility is available yet.

## Planned features

- Local API access, domain and tunnel inventory, native Home Assistant entities.
- CSV preview, backups and incremental synchronization (after hardware validation).
- Administrative UI, service profiles, diagnostics and automations in later versions.

HACS is the intended distribution path. Installation instructions and supported versions will be published when an installable alpha has been tested. This is not a Supervisor add-on.

## Development

Read [AGENTS.md](AGENTS.md), [ATOMOS_API.md](ATOMOS_API.md), [FIRST_TASK.md](FIRST_TASK.md) and [ROADMAP.md](ROADMAP.md). See [DEVELOPMENT.md](DEVELOPMENT.md), [SECURITY.md](SECURITY.md) and [CONTRIBUTING.md](CONTRIBUTING.md).

[Русская документация](README_RU.md)

## Credits and license

Thanks to [lReDragol](https://github.com/lReDragol) for [Deeper Tools v4.1](https://greasyfork.org/ru/scripts/527972-deeper-tools/code), an MIT-licensed source of API research. This independent project is not affiliated with Deeper Network or Home Assistant. Original project code is MIT-licensed; any reused code must retain its upstream notices. See LICENSE in the repository.