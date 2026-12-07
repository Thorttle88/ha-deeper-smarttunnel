# Development

Use a task branch and read AGENTS.md and FIRST_TASK.md. Choose supported Python/Home Assistant versions using current official documentation. Keep runtime code and resources under custom_components/deeper_smarttunnel. Separate API transport, pure planning logic, HA lifecycle and UI. Mock all network traffic in CI. Add pytest, Ruff, Hassfest and HACS checks with the first implementation. No real device credentials or exports in fixtures. Document exact setup commands once dependencies are selected.

References: https://developers.home-assistant.io/ and https://www.hacs.dev/docs/publish/integration/ .