#!/usr/bin/env python3
"""eSim Automated Tool Manager - install, version-check and dependency-check
external tools used by eSim. Usage: python3 tool_manager.py -h"""
import argparse, json, logging, platform, re, shutil, subprocess, sys
from pathlib import Path

HERE = Path(__file__).parent
REGISTRY = HERE / "tools.json"
LOG_FILE = HERE / "tool_manager.log"

logging.basicConfig(filename=LOG_FILE, level=logging.INFO,
                    format="%(asctime)s [%(levelname)s] %(message)s")
log = logging.getLogger("tm")


# ---------- Module 1: Registry ----------
def load_registry():
    with open(REGISTRY) as f:
        return json.load(f)


# ---------- Module 2: Platform / package manager detection ----------
def detect_pm():
    """Return (package_manager_key, install_command_prefix)."""
    osname = platform.system()
    if osname == "Linux" and shutil.which("apt-get"):
        return "apt", ["sudo", "apt-get", "install", "-y"]
    if osname == "Darwin" and shutil.which("brew"):
        return "brew", ["brew", "install"]
    if osname == "Windows" and shutil.which("choco"):
        return "choco", ["choco", "install", "-y"]
    return None, None


# ---------- Module 3: Version checker ----------
def vtuple(v):
    return tuple(int(x) for x in re.findall(r"\d+", v))


def installed_version(spec):
    """Return version string, or None if tool is missing / unparsable."""
    exe = spec["check_cmd"][0]
    if not shutil.which(exe):
        return None
    try:
        out = subprocess.run(spec["check_cmd"], capture_output=True,
                             text=True, timeout=15)
        m = re.search(spec["version_regex"], out.stdout + out.stderr)
        return m.group(1) if m else "unknown"
    except (OSError, subprocess.TimeoutExpired) as e:
        log.error("version check failed for %s: %s", exe, e)
        return None


def status(spec):
    v = installed_version(spec)
    if v is None:
        return "MISSING", None
    if v == "unknown":
        return "UNKNOWN", v
    ok = vtuple(v) >= vtuple(spec["required_version"])
    return ("OK" if ok else "OUTDATED"), v


# ---------- Module 4: Dependency checker ----------
def resolve_order(reg, name, seen=None):
    """Depth-first dependency order; detects cycles / unknown deps."""
    seen = seen or []
    if name in seen:
        raise ValueError(f"Circular dependency: {' -> '.join(seen + [name])}")
    if name not in reg:
        raise KeyError(f"Unknown tool/dependency: {name}")
    order = []
    for dep in reg[name].get("depends_on", []):
        for d in resolve_order(reg, dep, seen + [name]):
            if d not in order:
                order.append(d)
    order.append(name)
    return order


def check_deps(reg, name):
    missing = []
    for dep in resolve_order(reg, name)[:-1]:
        st, _ = status(reg[dep])
        if st in ("MISSING", "OUTDATED"):
            missing.append((dep, st))
    return missing


# ---------- Module 5: Installer ----------
def install(reg, name, dry_run=False):
    pm, prefix = detect_pm()
    if not pm:
        msg = "No supported package manager (apt/brew/choco) found."
        print("ERROR:", msg); log.error(msg); return False
    for tool in resolve_order(reg, name):
        st, v = status(reg[tool])
        if st == "OK":
            print(f"[skip] {tool} already OK (v{v})"); continue
        pkg = reg[tool]["packages"].get(pm)
        if not pkg:
            print(f"ERROR: no {pm} package defined for {tool}")
            log.error("no %s package for %s", pm, tool); return False
        cmd = prefix + [pkg]
        print(("[dry-run] " if dry_run else "[install] ") + " ".join(cmd))
        log.info("%s%s", "DRY " if dry_run else "", " ".join(cmd))
        if dry_run:
            continue
        r = subprocess.run(cmd)
        if r.returncode != 0:
            print(f"ERROR: install of {tool} failed"); log.error("install %s failed", tool)
            return False
        log.info("installed %s (v%s)", tool, installed_version(reg[tool]))
    return True


# ---------- Module 6: CLI ----------
def cmd_list(reg, _):
    print(f"{'TOOL':<10}{'STATUS':<10}{'FOUND':<10}{'REQUIRED':<10}DESCRIPTION")
    for name, spec in reg.items():
        st, v = status(spec)
        print(f"{name:<10}{st:<10}{(v or '-'):<10}{'>=' + spec['required_version']:<10}{spec['description']}")
    log.info("list executed")


def cmd_deps(reg, args):
    try:
        order = resolve_order(reg, args.tool)
    except (KeyError, ValueError) as e:
        print("ERROR:", e); return 1
    print("Install order:", " -> ".join(order))
    missing = check_deps(reg, args.tool)
    if missing:
        for d, st in missing:
            print(f"  ! dependency {d}: {st}")
    else:
        print("  All dependencies satisfied.")


def cmd_install(reg, args):
    return 0 if install(reg, args.tool, args.dry_run) else 1


def cmd_log(_, args):
    if LOG_FILE.exists():
        print("".join(LOG_FILE.read_text().splitlines(True)[-args.n:]))


def main():
    p = argparse.ArgumentParser(description="eSim Automated Tool Manager")
    sub = p.add_subparsers(dest="cmd", required=True)
    sub.add_parser("list", help="show tools, versions, status")
    d = sub.add_parser("deps", help="check dependencies of a tool"); d.add_argument("tool")
    i = sub.add_parser("install", help="install a tool + its dependencies")
    i.add_argument("tool"); i.add_argument("--dry-run", action="store_true")
    l = sub.add_parser("log", help="show recent log"); l.add_argument("-n", type=int, default=20)
    args = p.parse_args()
    reg = load_registry()
    sys.exit({"list": cmd_list, "deps": cmd_deps,
              "install": cmd_install, "log": cmd_log}[args.cmd](reg, args) or 0)


if __name__ == "__main__":
    main()
