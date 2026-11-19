# eSim Automated Tool Manager

CLI tool (Python 3.8+, no external libraries) that installs, version-checks and
dependency-checks the external tools eSim relies on (ngspice, KiCad, GHDL, Python).

## Requirements covered (FOSSEE Task 5)
1. Tool Installation Management (apt / Homebrew / Chocolatey, dependency-ordered)
2. Dependency Checker (missing / outdated / circular dependency detection)
3. Version checking against minimum required versions
4. CLI with tool list, versions and an action log

## Run
```bash
python3 tool_manager.py list                    # tools, versions, status
python3 tool_manager.py deps ngspice            # dependency check + install order
python3 tool_manager.py install ngspice --dry-run   # show what would run
python3 tool_manager.py install ngspice         # real install (needs sudo on Linux)
python3 tool_manager.py log -n 20               # recent actions
```
Add a new tool by adding an entry to `tools.json` - no code changes needed.

## Files
- `tool_manager.py` - code
- `tools.json` - tool registry
- `DESIGN.md` - design document
