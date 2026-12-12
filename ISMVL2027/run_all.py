#!/usr/bin/env python3
"""Run every check of the TRIA paper and print one summary.

    python3 run_all.py            # all scripts
    python3 run_all.py --quick    # skip the scripts that call Yosys (v04, v06, v13)

Needs Python 3.9+ and numpy; v04, v06 and v13 elaborate rtl/*.v with Yosys (pip install yowasp-yosys, or a yosys binary on PATH).
Logs and JSON results go to results/; temporary netlists to build/.  Seeds are fixed in the scripts.
Exit status: 0 = every script ran and every check passed; 1 = a check failed; 2 = nothing failed but a script was skipped (--quick, or no Yosys).
The Yosys command found here is handed to the scripts through the environment variable TRIA_YOSYS."""
import json, os, re, shutil, subprocess, sys, time

HERE = os.path.dirname(os.path.abspath(__file__))
VER, RTL, BUILD, OUT = (os.path.join(HERE, d) for d in ("verify", "rtl", "build", "results"))
QUICK = "--quick" in sys.argv

# (script, paper check ids, needs yosys)
SCRIPTS = [("v04_verify.py", "V1-V13 (S1-S13)", True), ("v06_verify.py", "V14-V20", True),
           ("v07_verify.py", "V21-V22", False), ("v08_verify.py", "V23-V24", False), ("v09_verify.py", "V25-V28", False),
           ("v10_verify.py", "V29, V36", False), ("v11_verify.py", "V30", False), ("v12_verify.py", "V31", False),
           ("v13_verify.py", "V32-V37", True)]


def yosys():
    for cmd in (["yowasp-yosys"], ["yosys"], [sys.executable, "-c", "import sys, yowasp_yosys; sys.exit(yowasp_yosys.run_yosys(sys.argv[1:]))"]):
        try:
            subprocess.run(cmd + ["-V"], check=True, capture_output=True)
            return cmd
        except (OSError, subprocess.CalledProcessError):
            continue
    return None


def env_info(cmd):
    """results/environment.txt: the tool versions behind the logged numbers."""
    lines = ["python " + sys.version.split()[0]]
    try:
        import numpy; lines.append("numpy " + numpy.__version__)
    except ImportError:
        lines.append("numpy missing")
    if cmd:
        v = subprocess.run(cmd + ["-V"], capture_output=True, text=True)
        lines.append("yosys command: " + " ".join(cmd)); lines.append((v.stdout + v.stderr).strip())
    else:
        lines.append("yosys: not found")
    lines.append("ABC is the copy built into Yosys; optimized figures use: abc -g simple")
    open(os.path.join(OUT, "environment.txt"), "w").write("\n".join(lines) + "\n")


def synth_v04(cmd):
    """Gate-level netlists read by v04_verify.py (chai_ops.json, c9_raw.json): elaborate, no ABC."""
    for top in ("chai_ops", "c9_raw"):
        script = (f"read_verilog -sv {RTL}/bid_chai.v; hierarchy -top {top}; proc; flatten; opt -full; techmap; "
                  f"simplemap; opt -full; opt_clean; write_json {BUILD}/{top}.json")
        subprocess.run(cmd + ["-q", "-p", script], check=True, capture_output=True)


def main():
    shutil.rmtree(BUILD, ignore_errors=True); os.makedirs(BUILD); os.makedirs(OUT, exist_ok=True)
    ys = yosys()
    rows, allok, skipped = [], True, False
    env_info(ys)
    for name, ids, need in SCRIPTS:
        if need and (QUICK or ys is None):
            rows.append((name, ids, "skipped", "--quick" if QUICK else "no Yosys found", 0.0)); skipped = True
            continue
        t0 = time.time()
        if name == "v04_verify.py":
            synth_v04(ys)
        env = dict(os.environ, PYTHONHASHSEED="0", TRIA_YOSYS=json.dumps(ys))
        p = subprocess.run([sys.executable, "-I", os.path.join(VER, name)], cwd=BUILD, capture_output=True, text=True, env=env)
        log = p.stdout + p.stderr
        open(os.path.join(OUT, name.replace(".py", ".log")), "w").write(log)
        npass = len(re.findall(r"^PASS", log, re.M)); nfail = len(re.findall(r"^FAIL", log, re.M))
        ok = p.returncode == 0 and nfail == 0 and npass > 0
        allok &= ok
        rows.append((name, ids, f"{npass} of {npass + nfail}", "pass" if ok else "FAIL", time.time() - t0))
        for f in os.listdir(BUILD):                                   # keep the per-script JSON results
            if f.endswith("_results.json"):
                shutil.copy(os.path.join(BUILD, f), OUT)
        for f in ("v06_results.json", "v06_costs.json"):               # v06 writes next to itself
            if os.path.exists(os.path.join(VER, f)):
                shutil.move(os.path.join(VER, f), os.path.join(OUT, f))
    print("%-16s %-18s %-10s %-8s %s" % ("script", "paper checks", "passed", "status", "seconds"))
    for n, i, c, s, t in rows:
        print("%-16s %-18s %-10s %-8s %.0f" % (n, i, c, s, t))
    json.dump([dict(script=n, checks=i, passed=c, status=s) for n, i, c, s, t in rows], open(os.path.join(OUT, "summary.json"), "w"), indent=1)
    if not allok:
        print("SOME CHECKS FAILED"); return 1
    if skipped:
        print("PARTIAL PASS: the scripts marked skipped were not run"); return 2
    print("ALL PASS"); return 0


if __name__ == "__main__":
    sys.exit(main())
