#!/usr/bin/env python3
"""
install.py - Autonomic DTNMA Framework Installer & Collaborative Sync Tool
==========================================================================
Provides seamless 2-way integration between the ADTNM research repository
and The ONE Simulator (https://github.com/akeranen/the-one).

Designed for iterative, collaborative multi-developer workflows:
- Forward deployment: Inject or update ADTNM files in The ONE.
- Live-Link mode: Hard-link / symlink files for instantaneous live editing across IDEs.
- Sync-back mode: Automatically pull edits made in The ONE back into ADTNM for git commit.
- Status audit: Compare file timestamps and hashes between ADTNM and The ONE.

Usage:
    python install.py --one-dir <path-to-the-one>            # Standard copy & compile
    python install.py --mode link --one-dir <path>          # Live-link for simultaneous edits
    python install.py --sync-back --one-dir <path>          # Pull changes from simulator into repo
    python install.py --status --one-dir <path>             # Check sync status between repo & simulator
    python install.py --help
"""

import os
import sys
import shutil
import hashlib
import argparse
import subprocess
from pathlib import Path

COLOR_GREEN = "\033[92m" if sys.platform != "win32" or "WT_SESSION" in os.environ else ""
COLOR_YELLOW = "\033[93m" if sys.platform != "win32" or "WT_SESSION" in os.environ else ""
COLOR_RED = "\033[91m" if sys.platform != "win32" or "WT_SESSION" in os.environ else ""
COLOR_CYAN = "\033[96m" if sys.platform != "win32" or "WT_SESSION" in os.environ else ""
COLOR_MAGENTA = "\033[95m" if sys.platform != "win32" or "WT_SESSION" in os.environ else ""
COLOR_RESET = "\033[0m" if sys.platform != "win32" or "WT_SESSION" in os.environ else ""

def log_info(msg):
    print(f"{COLOR_CYAN}[INFO]{COLOR_RESET} {msg}")

def log_success(msg):
    print(f"{COLOR_GREEN}[SUCCESS]{COLOR_RESET} {msg}")

def log_warn(msg):
    print(f"{COLOR_YELLOW}[WARN]{COLOR_RESET} {msg}")

def log_error(msg):
    print(f"{COLOR_RED}[ERROR]{COLOR_RESET} {msg}")

def file_hash(path: Path) -> str:
    """Calculates SHA256 of a file."""
    h = hashlib.sha256()
    with open(path, "rb") as f:
        while chunk := f.read(65536):
            h.update(chunk)
    return h.hexdigest()

def validate_one_dir(one_dir: Path) -> bool:
    """Verifies that the target directory looks like The ONE Simulator."""
    indicators = [
        one_dir / "src" / "core" / "DTNSim.java",
        one_dir / "src" / "routing" / "MessageRouter.java",
        one_dir / "src" / "routing" / "ActiveRouter.java",
        one_dir / "src" / "routing" / "ProphetRouter.java",
    ]
    return all(p.is_file() for p in indicators)

def patch_file(file_path: Path, old_str: str, new_str: str, description: str, check_str: str = None):
    """Safely patches a target file, creating a .bak copy first."""
    if not file_path.is_file():
        log_error(f"Cannot patch missing file: {file_path}")
        return False

    content = file_path.read_text(encoding="utf-8")
    marker = check_str if check_str is not None else new_str
    if marker in content:
        log_info(f"{file_path.name} already has {description} - skipping patch.")
        return True

    if old_str not in content:
        log_warn(f"Could not locate expected signature in {file_path.name} to apply {description}.")
        return False

    backup_path = file_path.with_suffix(file_path.suffix + ".bak")
    if not backup_path.exists():
        shutil.copy2(file_path, backup_path)
        log_info(f"Created backup: {backup_path.name}")

    updated_content = content.replace(old_str, new_str, 1)
    file_path.write_text(updated_content, encoding="utf-8")
    log_success(f"Successfully patched {file_path.name}: {description}")
    return True

def link_or_copy(src_file: Path, dest_file: Path, mode: str):
    """Copies or hardlinks/symlinks a file based on mode."""
    dest_file.parent.mkdir(parents=True, exist_ok=True)
    if dest_file.exists():
        try:
            dest_file.unlink()
        except Exception:
            pass

    if mode == "link":
        try:
            # On Windows/POSIX, os.link creates a hard link (same inode/MFT entry)
            os.link(src_file, dest_file)
            return True
        except Exception as e:
            log_warn(f"Hard-link failed for {src_file.name} ({e}), falling back to copy.")
            shutil.copy2(src_file, dest_file)
            return True
    else:
        shutil.copy2(src_file, dest_file)
        return True

def deploy_tree(src_dir: Path, dest_dir: Path, pattern: str = "*", mode: str = "copy"):
    """Copies or links matching files from source to destination directory."""
    dest_dir.mkdir(parents=True, exist_ok=True)
    count = 0
    for src_file in src_dir.glob(pattern):
        if src_file.is_file():
            link_or_copy(src_file, dest_dir / src_file.name, mode)
            count += 1
    return count

def optimize_launch_scripts(one_dir: Path):
    """Updates one.bat and one.sh with tuned JVM parameters."""
    one_bat = one_dir / "one.bat"
    if one_bat.is_file():
        bat_content = one_bat.read_text(encoding="utf-8", errors="ignore")
        if "-Xmx512M" in bat_content:
            bat_content = bat_content.replace(
                "-Xmx512M",
                "-server -Xms1G -Xmx4G -XX:+UseParallelGC"
            )
            one_bat.write_text(bat_content, encoding="utf-8")
            log_success("Optimized one.bat with '-server -Xms1G -Xmx4G -XX:+UseParallelGC'")

    one_sh = one_dir / "one.sh"
    if one_sh.is_file():
        sh_content = one_sh.read_text(encoding="utf-8", errors="ignore")
        if "-Xmx512M" in sh_content:
            sh_content = sh_content.replace(
                "-Xmx512M",
                "-server -Xms1G -Xmx4G -XX:+UseParallelGC"
            )
            one_sh.write_text(sh_content, encoding="utf-8")
            log_success("Optimized one.sh with '-server -Xms1G -Xmx4G -XX:+UseParallelGC'")

def compile_one(one_dir: Path) -> bool:
    """Invokes javac directly on Windows/POSIX so compiler failures never hide behind batch exit codes."""
    log_info("Compiling The ONE Simulator with DTNMA components...")
    try:
        sep = ";" if sys.platform == "win32" else ":"
        (one_dir / "target").mkdir(parents=True, exist_ok=True)
        src_globs = [
            "src/core/*.java", "src/movement/*.java", "src/report/*.java",
            "src/routing/*.java", "src/routing/util/*.java", "src/gui/*.java",
            "src/input/*.java", "src/applications/*.java", "src/interfaces/*.java",
        ]
        # Expand globs in Python so cross-platform javac receives exact source paths
        src_files = []
        for g in src_globs:
            src_files.extend(str(p.relative_to(one_dir)) for p in sorted(one_dir.glob(g)))
        cmd = [
            "javac", "-sourcepath", "src", "-d", "target",
            "-cp", f"lib/ECLA.jar{sep}lib/DTNConsoleConnection.jar",
        ] + src_files
        proc = subprocess.run(cmd, cwd=str(one_dir), capture_output=True, text=True)

        # Ensure GUI icon resources exist alongside target
        btn_dest = one_dir / "target" / "gui" / "buttonGraphics"
        btn_src = one_dir / "src" / "gui" / "buttonGraphics"
        if not btn_dest.exists() and btn_src.is_dir():
            shutil.copytree(btn_src, btn_dest)

        if proc.returncode == 0:
            log_success("Compilation finished successfully (Exit Code 0).")
            return True
        else:
            log_error(f"Compilation failed with exit code {proc.returncode}:\n{proc.stderr or proc.stdout}")
            return False
    except Exception as e:
        log_error(f"Failed to execute compiler: {e}")
        return False

def run_smoke_test(one_dir: Path) -> bool:
    """Executes a 1-run test using scenario_dtnma.txt to ensure runtime stability."""
    log_info("Running DTNMA benchmark smoke test...")
    scenario_path = one_dir / "scenarios" / "scenario_dtnma.txt"
    if not scenario_path.is_file():
        log_warn("scenario_dtnma.txt not found, skipping smoke test.")
        return True

    try:
        cp = "target;lib/ECLA.jar;lib/DTNConsoleConnection.jar" if sys.platform == "win32" else "target:lib/ECLA.jar:lib/DTNConsoleConnection.jar"
        cmd = ["java", "-cp", cp, "core.DTNSim", "-b", "1", "scenarios/scenario_dtnma.txt"]
        proc = subprocess.run(cmd, cwd=str(one_dir), capture_output=True, text=True)
        if proc.returncode == 0:
            log_success("Smoke test passed: Simulation completed with exit code 0.")
            return True
        else:
            log_warn(f"Smoke test returned code {proc.returncode}:\n{proc.stderr or proc.stdout}")
            return False
    except Exception as e:
        log_warn(f"Could not execute smoke test: {e}")
        return False

def get_tracked_file_pairs(repo_dir: Path, one_dir: Path):
    """Returns mapping of (relative_path, repo_path, simulator_path) for tracked files."""
    pairs = []

    # Java routing files
    for f in (repo_dir / "src" / "routing").glob("*.java"):
        pairs.append((Path("src") / "routing" / f.name, f, one_dir / "src" / "routing" / f.name))

    # Java report files
    for f in (repo_dir / "src" / "report").glob("*.java"):
        pairs.append((Path("src") / "report" / f.name, f, one_dir / "src" / "report" / f.name))

    # Scenarios and rules (top-level and suite24h subdirectory)
    for f in (repo_dir / "scenarios").glob("*.txt"):
        pairs.append((Path("scenarios") / f.name, f, one_dir / "scenarios" / f.name))
    suite24h_dir = repo_dir / "scenarios" / "suite24h"
    if suite24h_dir.is_dir():
        for f in sorted(suite24h_dir.glob("*.txt")):
            pairs.append((Path("scenarios") / "suite24h" / f.name, f, one_dir / "scenarios" / "suite24h" / f.name))

    # Runner & Validation scripts
    for name in ["parallel_batch_runner.py", "validate_mobility_scenarios.py", "run_mobility_campaign.py", "run_suite24h_campaign.py"]:
        rf = repo_dir / "tools" / name
        if rf.is_file():
            pairs.append((Path(name), rf, one_dir / name))

    return pairs

def audit_status(repo_dir: Path, one_dir: Path):
    """Compares files between ADTNM repo and The ONE simulator directory."""
    pairs = get_tracked_file_pairs(repo_dir, one_dir)
    print("\n" + "=" * 78)
    print(f"{'FILE':<42} | {'STATUS':<15} | {'DIFF NOTE'}")
    print("=" * 78)

    in_sync = 0
    sim_newer = 0
    repo_newer = 0
    missing = 0

    for rel, repo_p, sim_p in pairs:
        if not sim_p.is_file():
            print(f"{str(rel):<42} | {COLOR_RED}MISSING IN SIM{COLOR_RESET} | Run install to deploy")
            missing += 1
        else:
            h_repo = file_hash(repo_p)
            h_sim = file_hash(sim_p)
            if h_repo == h_sim:
                print(f"{str(rel):<42} | {COLOR_GREEN}IN SYNC{COLOR_RESET}        | Hash match")
                in_sync += 1
            else:
                m_repo = repo_p.stat().st_mtime
                m_sim = sim_p.stat().st_mtime
                if m_sim > m_repo:
                    print(f"{str(rel):<42} | {COLOR_YELLOW}SIMULATOR NEWER{COLOR_RESET}| Needs sync-back to repo")
                    sim_newer += 1
                else:
                    print(f"{str(rel):<42} | {COLOR_CYAN}REPO NEWER{COLOR_RESET}     | Needs install deploy to sim")
                    repo_newer += 1

    print("=" * 78)
    print(f"Summary: {in_sync} in sync, {sim_newer} simulator newer, {repo_newer} repo newer, {missing} missing.")
    if sim_newer > 0:
        print(f"\n{COLOR_YELLOW}[TIP]{COLOR_RESET} Use 'python install.py --sync-back' to pull simulator changes into repo.")
    if repo_newer > 0 or missing > 0:
        print(f"\n{COLOR_CYAN}[TIP]{COLOR_RESET} Use 'python install.py' to deploy latest repo code into simulator.")
    print("=" * 78 + "\n")

def sync_back_to_repo(repo_dir: Path, one_dir: Path):
    """Pulls updated files from The ONE back into ADTNM for git commit."""
    pairs = get_tracked_file_pairs(repo_dir, one_dir)
    print("\n" + "=" * 78)
    print("  SYNC-BACK: PULLING MODIFICATIONS FROM THE ONE SIMULATOR INTO ADTNM REPO")
    print("=" * 78)

    synced_count = 0
    for rel, repo_p, sim_p in pairs:
        if sim_p.is_file():
            h_repo = file_hash(repo_p)
            h_sim = file_hash(sim_p)
            if h_repo != h_sim:
                m_repo = repo_p.stat().st_mtime
                m_sim = sim_p.stat().st_mtime
                if m_sim > m_repo:
                    shutil.copy2(sim_p, repo_p)
                    log_success(f"Synced back: {rel} (Simulator version -> Repo)")
                    synced_count += 1
                else:
                    log_warn(f"Skipped {rel}: Repo version has newer timestamp than simulator.")

    if synced_count == 0:
        log_info("All tracked files are already up-to-date with ADTNM repo.")
    else:
        log_success(f"Successfully synced {synced_count} updated file(s) into ADTNM.")
        print(f"\nYou can now commit the changes in ADTNM:")
        print("  cd ADTNM")
        print("  git status")
        print("  git add .")
        print("  git commit -m \"Update DTNMA framework components from simulation run\"")
        print("  git push origin main")
    print("=" * 78 + "\n")

def main():
    parser = argparse.ArgumentParser(
        description="Install & Sync Autonomic DTNMA Framework with The ONE Simulator."
    )
    parser.add_argument(
        "--one-dir", "-d",
        type=str,
        default=None,
        help="Path to The ONE Simulator directory (default: auto-detects '../the-one', etc.)"
    )
    parser.add_argument(
        "--mode", "-m",
        choices=["copy", "link"],
        default="copy",
        help="'copy' = regular file deployment; 'link' = hard-links files for instantaneous live editing across IDEs"
    )
    parser.add_argument(
        "--sync-back", "-s",
        action="store_true",
        help="Pull updated files from The ONE simulator back into ADTNM repo for git committing."
    )
    parser.add_argument(
        "--status",
        action="store_true",
        help="Display sync / comparison status between ADTNM repo and simulator."
    )
    parser.add_argument(
        "--no-compile",
        action="store_true",
        help="Skip automatic compilation of simulator after installing files."
    )
    parser.add_argument(
        "--smoke-test",
        action="store_true",
        default=True,
        help="Execute a benchmark smoke test simulation after compilation."
    )
    args = parser.parse_args()

    repo_dir = Path(__file__).resolve().parent

    # Locate ONE directory
    target_dir = None
    if args.one_dir:
        cand = Path(args.one_dir).resolve()
        if validate_one_dir(cand):
            target_dir = cand
        else:
            log_error(f"Provided path '{cand}' is not a valid ONE Simulator directory.")
            sys.exit(1)
    else:
        candidates = [
            repo_dir.parent / "the-one",
            repo_dir.parent / "the-one-master",
            repo_dir / "the-one",
        ]
        for c in candidates:
            if c.is_dir() and validate_one_dir(c):
                target_dir = c.resolve()
                break

    if not target_dir:
        print("\nCould not automatically locate The ONE Simulator directory.")
        user_input = input("Enter path to The ONE Simulator directory: ").strip()
        cand = Path(user_input).resolve()
        if cand.is_dir() and validate_one_dir(cand):
            target_dir = cand
        else:
            log_error(f"Invalid ONE Simulator directory: '{cand}'")
            sys.exit(1)

    # Status check mode
    if args.status:
        audit_status(repo_dir, target_dir)
        sys.exit(0)

    # Sync-back mode
    if args.sync_back:
        sync_back_to_repo(repo_dir, target_dir)
        sys.exit(0)

    # Deploy mode
    print("=" * 72)
    print("  AUTONOMIC DTNMA FRAMEWORK INSTALLER & DEPLOYER")
    print(f"  Mode: {args.mode.upper()} {'(Live-Linked Edits)' if args.mode == 'link' else '(File Copy)'}")
    print("=" * 72)
    log_info(f"Target ONE Simulator directory: {target_dir}")

    # 1. Deploy Java Source Files
    log_info("Deploying Java source code...")
    routing_src = repo_dir / "src" / "routing"
    routing_dest = target_dir / "src" / "routing"
    c_routing = deploy_tree(routing_src, routing_dest, "*.java", mode=args.mode)

    report_src = repo_dir / "src" / "report"
    report_dest = target_dir / "src" / "report"
    c_report = deploy_tree(report_src, report_dest, "*.java", mode=args.mode)
    log_success(f"Deployed {c_routing} routing classes and {c_report} report classes.")

    # 2. Patch ActiveRouter.java, ProphetRouter.java, MaxPropRouter.java, and EnergyModel.java
    log_info("Patching base ONE classes for DTNMA compatibility...")
    patch_results = []
    active_router = target_dir / "src" / "routing" / "ActiveRouter.java"
    patch_results.append(patch_file(
        active_router,
        "private EnergyModel energy;",
        "protected EnergyModel energy;",
        "accessible EnergyModel field (private -> protected)"
    ))
    patch_results.append(patch_file(
        active_router,
        "\tpublic boolean hasEnergy() {\n\t\treturn this.energy == null || this.energy.getEnergy() > 0;\n\t}",
        "\tpublic boolean hasEnergy() {\n\t\treturn this.energy == null || this.energy.getEnergy() > 0;\n\t}\n\n\t/**\n\t * Returns the router's EnergyModel (or null if energy modeling is disabled).\n\t */\n\tpublic EnergyModel getEnergyModel() {\n\t\treturn this.energy;\n\t}",
        "getEnergyModel() accessor"
    ))

    energy_model = target_dir / "src" / "routing" / "util" / "EnergyModel.java"
    patch_results.append(patch_file(
        energy_model,
        "\tprivate ModuleCommunicationBus comBus;\n\tprivate static Random rng = null;",
        "\tprivate ModuleCommunicationBus comBus;\n\tprivate static Random rng = null;\n\n\t/** Initial energy captured at node instantiation */\n\tprivate double initialEnergyCaptured;\n\t/** Cumulative energy accumulators (J) */\n\tprivate double scanEnergySpent = 0.0;\n\tprivate double discoveryEnergySpent = 0.0;\n\tprivate double dataTxEnergySpent = 0.0;\n\tprivate double ctrlTxEnergySpent = 0.0;",
        "Option E1 physical energy accumulators"
    ))
    patch_results.append(patch_file(
        energy_model,
        "\tprotected EnergyModel(EnergyModel proto) {\n\t\tthis.initEnergy = proto.initEnergy;\n\t\tsetEnergy(this.initEnergy);\n\t\tthis.scanEnergy = proto.scanEnergy;\n\t\tthis.transmitEnergy = proto.transmitEnergy;\n\t\tthis.warmupTime  = proto.warmupTime;\n\t\tthis.scanResponseEnergy = proto.scanResponseEnergy;\n\t\tthis.comBus = null;\n\t\tthis.lastUpdate = 0;\n\t}",
        "\tprotected EnergyModel(EnergyModel proto) {\n\t\tthis.initEnergy = proto.initEnergy;\n\t\tsetEnergy(this.initEnergy);\n\t\tthis.initialEnergyCaptured = this.currentEnergy;\n\t\tthis.scanEnergy = proto.scanEnergy;\n\t\tthis.transmitEnergy = proto.transmitEnergy;\n\t\tthis.warmupTime  = proto.warmupTime;\n\t\tthis.scanResponseEnergy = proto.scanResponseEnergy;\n\t\tthis.comBus = null;\n\t\tthis.lastUpdate = 0;\n\t\tthis.scanEnergySpent = 0.0;\n\t\tthis.discoveryEnergySpent = 0.0;\n\t\tthis.dataTxEnergySpent = 0.0;\n\t\tthis.ctrlTxEnergySpent = 0.0;\n\t}",
        "Option E1 copy constructor initialization"
    ))
    patch_results.append(patch_file(
        energy_model,
        "\tprotected void reduceEnergy(double amount) {\n\t\tif (SimClock.getTime() < this.warmupTime) {\n\t\t\treturn;\n\t\t}\n\n\t\tif (comBus == null) {\n\t\t\treturn; /* model not initialized (via update) yet */\n\t\t}\n\n\t\tif (amount >= this.currentEnergy) {\n\t\t\tcomBus.updateProperty(ENERGY_VALUE_ID, 0.0);\n\t\t} else {\n\t\t\tcomBus.updateDouble(ENERGY_VALUE_ID, -amount);\n\t\t}\n\n\t}\n\n\t/**\n\t * Reduces the energy reserve for the amount that is used when another\n\t * host connects (does device discovery)\n\t */\n\tpublic void reduceDiscoveryEnergy() {\n\t\treduceEnergy(this.scanResponseEnergy);\n\t}",
        "\tprotected void reduceEnergy(double amount) {\n\t\treduceEnergyActual(amount);\n\t}\n\n\t/**\n\t * Reduces energy and returns the actual positive energy deducted.\n\t */\n\tprotected double reduceEnergyActual(double amount) {\n\t\tif (SimClock.getTime() < this.warmupTime) {\n\t\t\treturn 0.0;\n\t\t}\n\n\t\tif (comBus == null || amount <= 0.0) {\n\t\t\treturn 0.0; /* model not initialized (via update) yet */\n\t\t}\n\n\t\tdouble actual = Math.min(amount, Math.max(0.0, this.currentEnergy));\n\t\tif (amount >= this.currentEnergy) {\n\t\t\tcomBus.updateProperty(ENERGY_VALUE_ID, 0.0);\n\t\t} else {\n\t\t\tcomBus.updateDouble(ENERGY_VALUE_ID, -amount);\n\t\t}\n\t\treturn actual;\n\t}\n\n\t/**\n\t * Reduces energy for management/control plane wire transmission (beacons/ACKs).\n\t */\n\tpublic double reduceControlEnergy(double amount) {\n\t\tdouble actual = reduceEnergyActual(amount);\n\t\tthis.ctrlTxEnergySpent += actual;\n\t\treturn actual;\n\t}\n\n\tpublic double getTransmitEnergy() {\n\t\treturn this.transmitEnergy;\n\t}\n\n\tpublic double getInitialEnergy() {\n\t\treturn this.initialEnergyCaptured;\n\t}\n\n\tpublic double getScanEnergySpent() {\n\t\treturn this.scanEnergySpent;\n\t}\n\n\tpublic double getDiscoveryEnergySpent() {\n\t\treturn this.discoveryEnergySpent;\n\t}\n\n\tpublic double getDataTxEnergySpent() {\n\t\treturn this.dataTxEnergySpent;\n\t}\n\n\tpublic double getCtrlTxEnergySpent() {\n\t\treturn this.ctrlTxEnergySpent;\n\t}\n\n\t/**\n\t * Reduces the energy reserve for the amount that is used when another\n\t * host connects (does device discovery)\n\t */\n\tpublic void reduceDiscoveryEnergy() {\n\t\tthis.discoveryEnergySpent += reduceEnergyActual(this.scanResponseEnergy);\n\t}",
        "Option E1 control energy debit and getters",
        check_str="public double reduceControlEnergy(double amount)"
    ))
    patch_results.append(patch_file(
        energy_model,
        "\t\tif (simTime > this.lastUpdate && iface.isTransferring()) {\n\t\t\t/* sending or receiving data */\n\t\t\treduceEnergy(delta * this.transmitEnergy);\n\t\t}\n\t\tthis.lastUpdate = simTime;\n\n\t\tif (iface.isScanning()) {\n\t\t\t/* scanning at this update round */\n\t\t\tif (iface.getTransmitRange() > 0) {\n\t\t\t\tif (delta < 1) {\n\t\t\t\t\treduceEnergy(this.scanEnergy * delta);\n\t\t\t\t} else {\n\t\t\t\t\treduceEnergy(this.scanEnergy);\n\t\t\t\t}\n\t\t\t}\n\t\t}",
        "\t\tif (simTime > this.lastUpdate && iface.isTransferring()) {\n\t\t\t/* sending or receiving data */\n\t\t\tthis.dataTxEnergySpent += reduceEnergyActual(delta * this.transmitEnergy);\n\t\t}\n\t\tthis.lastUpdate = simTime;\n\n\t\tif (iface.isScanning()) {\n\t\t\t/* scanning at this update round */\n\t\t\tif (iface.getTransmitRange() > 0) {\n\t\t\t\tif (delta < 1) {\n\t\t\t\t\tthis.scanEnergySpent += reduceEnergyActual(this.scanEnergy * delta);\n\t\t\t\t} else {\n\t\t\t\t\tthis.scanEnergySpent += reduceEnergyActual(this.scanEnergy);\n\t\t\t\t}\n\t\t\t}\n\t\t}",
        "Option E1 scan and data-TX energy accumulators"
    ))

    prophet_router = target_dir / "src" / "routing" / "ProphetRouter.java"
    patch_results.append(patch_file(
        prophet_router,
        "private Map<DTNHost, Double> getDeliveryPreds()",
        "public Map<DTNHost, Double> getDeliveryPreds()",
        "accessible delivery predictions (private -> public)"
    ))

    prophet_v2 = target_dir / "src" / "routing" / "ProphetV2Router.java"
    patch_results.append(patch_file(
        prophet_v2,
        "private Tuple<Message, Connection> tryOtherMessages()",
        "protected Tuple<Message, Connection> tryOtherMessages()",
        "subclass-overridable tryOtherMessages (private -> protected)"
    ))

    maxprop_router = target_dir / "src" / "routing" / "MaxPropRouter.java"
    patch_results.append(patch_file(
        maxprop_router,
        "private Set<String> ackedMessageIds;",
        "protected Set<String> ackedMessageIds;",
        "subclass-accessible ackedMessageIds (private -> protected)"
    ))
    patch_results.append(patch_file(
        maxprop_router,
        "private Map<DTNHost, Set<String>> sentMessages;",
        "protected Map<DTNHost, Set<String>> sentMessages;",
        "subclass-accessible sentMessages (private -> protected)"
    ))
    patch_results.append(patch_file(
        maxprop_router,
        "private Tuple<Message, Connection> tryOtherMessages()",
        "protected Tuple<Message, Connection> tryOtherMessages()",
        "subclass-overridable tryOtherMessages (private -> protected)"
    ))
    patch_results.append(patch_file(
        maxprop_router,
        "private class MaxPropComparator implements Comparator<Message>",
        "protected class MaxPropComparator implements Comparator<Message>",
        "subclass-accessible MaxPropComparator (private -> protected)"
    ))
    patch_results.append(patch_file(
        maxprop_router,
        "private class MaxPropTupleComparator",
        "protected class MaxPropTupleComparator",
        "subclass-accessible MaxPropTupleComparator (private -> protected)"
    ))

    if not all(patch_results):
        log_error("One or more required base-class patches failed to apply.")
        sys.exit(1)

    # 3. Deploy Scenarios & Rules
    log_info("Deploying scenario configurations and declarative rules...")
    scenarios_src = repo_dir / "scenarios"
    scenarios_dest = target_dir / "scenarios"
    c_scenarios = deploy_tree(scenarios_src, scenarios_dest, "*.txt", mode=args.mode)
    if (scenarios_src / "suite24h").is_dir():
        c_scenarios += deploy_tree(scenarios_src / "suite24h", scenarios_dest / "suite24h", "*.txt", mode=args.mode)
    log_success(f"Deployed {c_scenarios} scenario and rule configuration files.")

    # 4. Deploy Tools
    log_info("Deploying runner and validation scripts...")
    tools_src = repo_dir / "tools"
    for tool_name in ["parallel_batch_runner.py", "validate_mobility_scenarios.py", "run_mobility_campaign.py", "run_suite24h_campaign.py"]:
        tf = tools_src / tool_name
        if tf.is_file():
            link_or_copy(tf, target_dir / tool_name, mode=args.mode)
            log_info(f"Installed {tool_name}")

    # 5. Optimize memory launch scripts
    optimize_launch_scripts(target_dir)

    # 6. Compilation
    if not args.no_compile:
        comp_ok = compile_one(target_dir)
        if not comp_ok:
            log_error("Compilation failed. Exiting with status 1.")
            sys.exit(1)
        elif args.smoke_test:
            if not run_smoke_test(target_dir):
                log_error("Smoke test failed. Exiting with status 1.")
                sys.exit(1)

    print("\n" + "=" * 72)
    print("  INSTALLATION COMPLETE!")
    print("=" * 72)
    print("Workflow Tips:")
    print("  - Check sync status:     python install.py --status")
    print("  - Pull edits to repo:    python install.py --sync-back")
    print("  - Run simulation:        ./one.bat -b 1 scenarios/scenario_dtnma.txt")
    print("  - Validate scenarios:    python tools/validate_mobility_scenarios.py --one-dir . --smoke")
    print("=" * 72 + "\n")

if __name__ == "__main__":
    main()
