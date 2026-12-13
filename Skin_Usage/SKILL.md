---
name: codex-skin-usage
description: Install, switch, restore or troubleshoot an existing Codex Desktop Skin on Windows. Use for launch setup, per-Skin appearance and language changes.
---

# Codex Skin usage

Resolve commands and references from this package, which includes its own runtime.

For a running client, use **主题 / Skin** to switch themes, change layout/opacity or language. Reuse known configuration and user choices; daily adjustments need no new inventory or environment scan.

When local state is unknown, run `python Inspect-Skin.py status` once. Brief JSON combines theme/version/configuration metadata without starting anything. `--state <session.json>` includes an explicitly known session's saved status; `--format full` adds details only when needed. Disk snapshots are not live identity or visual verification.

Load only the relevant reference:

- Configuration, start or restore: [launch](references/launch.md).
- Actual failure: `python Inspect-Skin.py recovery --query "<symptom>" --language <locale>` returns at most three cases. Read [recovery](references/recovery.md) to record a verified fix. Never preload the catalog/history or automatically execute suggested fixes.
- Version limits: [compatibility](references/compatibility.md). Language edits: [localization](references/localization.md).
- Packaging: `python Build-Zip.py --output <new-zip-outside-package>` uses the reviewed allowlist.

Preserve the official Store client, login/profile, existing launch route and network choice. Never patch app files, force-close a client, weaken owner checks or silently migrate Python/PowerShell state. Prefer exact profiles. Otherwise use the most recent configured layout boundary at or below the actual client version. Record client and profile versions separately when investigating UI changes. Inspect relevant visible UI only; exclude external pages and protected contents. Loaded status or matched selectors do not prove visual correctness.

Keep private recovery records outside releases. They supply historical evidence only. Consult the [manual](README.md) for setup details.
