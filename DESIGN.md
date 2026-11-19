# Design Document - eSim Automated Tool Manager

## 1. Problem
eSim depends on several external tools. Installing them by hand is error-prone,
and version mismatches or missing dependencies break eSim at runtime.

## 2. Goals
Automate install, version checking and dependency checking with a simple,
extensible CLI and a persistent action log.

## 3. Architecture
```
 CLI (argparse)
   |
   +--> Registry (tools.json)         what tools exist, versions, packages, deps
   +--> Platform Detector             apt / brew / choco
   +--> Version Checker               run tool, regex version, compare
   +--> Dependency Resolver           DFS ordering, cycle + unknown detection
   +--> Installer                     builds PM command, runs / dry-runs
   +--> Logger (tool_manager.log)     every action and error
```

## 4. Modules
| Module | Function(s) | Responsibility |
|---|---|---|
| Registry | `load_registry` | Data-driven tool definitions; add tools without code changes |
| Platform detection | `detect_pm` | Picks apt (Linux), Homebrew (macOS), Chocolatey (Windows) |
| Version checker | `installed_version`, `status` | Returns OK / OUTDATED / MISSING / UNKNOWN |
| Dependency checker | `resolve_order`, `check_deps` | Topological order; flags circular or unknown deps |
| Installer | `install` | Installs dependencies first, skips tools already OK, supports `--dry-run` |
| CLI + log | `main`, `cmd_*` | list / deps / install / log |

## 5. Interaction flow (install ngspice)
1. CLI loads registry and detects package manager.
2. Resolver returns order: `python3 -> ngspice`.
3. For each tool: version check -> skip if OK -> else run PM install command.
4. Each step and any failure is written to the log; non-zero exit code on error.

## 6. Design choices
- Standard library only, so it runs anywhere Python does.
- JSON registry keeps tools configurable and modular.
- Dry-run mode for safe testing.
- Version compare uses numeric tuples (so 3.10 > 3.9).

## 7. Limitations / future work
- Update command (compare against latest repo version), configuration handling
  (PATH / env vars), and a GUI are planned extensions.
- Pinning an exact version per package manager is not yet supported.
