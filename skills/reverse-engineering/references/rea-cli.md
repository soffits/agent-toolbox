# REA CLI

REA (`rea-agents` on npm, https://github.com/morluto/rea, MIT) wraps analyzers for many target types behind one CLI.

## Cost and pinning

Heavy even through `npx`: v6.4.0 unpacks to ~7.8 MB across 1161 files with ~34 runtime deps, all downloaded into `~/.npm/_npx` on first run. It releases several versions a week, so pin the version and expect tool names and flags to drift.

```
npx -y rea-agents@6.4.0 <command> [args] --format json
npx -y rea-agents@6.4.0 <command> --help      # options; --schema for JSON input
```

## Setup, upgrade and the MCP server are not used

`rea setup` writes into agent configs it finds, installs Hopper, and asks for root via `pkexec`; `upgrade` moves off the pinned version; the MCP server would add about 170 tools to the context.

## Output

- Streams `rea_progress` lines first; the last JSON object is the result.
- For big results use `--token-limit`/`--token-offset`, or `inspect-analysis-view` on the returned evidence ID, instead of re-running the analysis.
- Change the input or fix the blocker before repeating an analysis or a rejected call.

## First command by target

- ASAR or extracted JavaScript/Electron app: `analyze-javascript-application` (or `analyze <dir>`). The CLI has no summary mode (that's MCP-only), so on large apps cap the output with `--token-limit` or `--filter-output`, then drill in with `inspect-analysis-view`; trace with `trace-application-feature`.
- ZIP/APK/IPA/MSIX/DMG member inventory: `inspect-artifact`, `extract-artifact`.
- APK code: `inspect-android-package`, then `search-android-classes`, `inspect-android-class`, `inspect-android-method`, `trace-android-references`.
- .NET/managed PE: `inspect-managed-artifact`, `inspect-managed-members`.
- PE resources and icons: `inspect-pe-resources`. Linux ELF layout, symbols, mitigations: `inspect-binary-layout`. ELF core dump: `inspect-recorded-crash`.
- Firmware: `inspect-firmware-regions`, `extract-firmware` (need Binwalk or Unblob installed).
- HAR or mitmproxy capture: `inspect-web-network-capture`.
- Native executable or library: `analyze`, `decompile`, `function`, `xrefs`, `search`. These need a deep-analysis engine (below).

## Host notes (v6.4.0)

- `doctor` calls Debian 13 an unsupported host, but the engine-free analyzers above work.
- Native decompiling needs Ghidra 12.1.x plus a full JDK 21 with `javac` (`GHIDRA_INSTALL_DIR`, `JAVA_HOME`); `doctor --format json` shows whether they're configured.
- A small container can't hold large binaries; use a bigger machine for them.

## Upstream guides

Copy the package's bundled playbook folder out of `npm pack rea-agents@<ver>` (unpacked in scratch) when you need them, and again when the pinned version changes. Read only the one you need. They name MCP tools; the CLI command is the same name with dashes (`inspect_android_package` -> `inspect-android-package`). Skip their setup and connection advice.

- `native-and-artifacts.md`: native binaries, managed assemblies, archives, extraction, NativeAOT.
- `javascript-applications.md`: ASAR/Electron graphs, module views, feature tracing, version comparison.
- `android-applications.md`: APK declarations, classes, methods, references.
- `runtime-observation.md`: passive browser/Electron observation and matching it to static results.
- `evidence-workflows.md`: paging results, comparisons, remaining unknowns, verification.
- Upstream's original playbook: `../SKILL.md` in that folder.
