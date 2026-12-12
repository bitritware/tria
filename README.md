TRIA

Executable models, RTL and verification scripts for **TRIA: A Mode-Switched Dual-Chain Architecture for Binary and
Balanced-Ternary Computing** (submitted to ISMVL 2027).

TRIA stores each balanced-ternary digit in a bit pair (BID). One mode flag, `Zctrl`, selects whether the two stored chains
are read as two independent binary words or as one difference-coupled balanced-ternary word. Boolean functions of the bit
pairs compose into all 19 683 two-operand three-valued functions (XY3, G3, C9), and a balanced-ternary adder is built from
two binary adders followed by combine and translate stages.

| directory | contents |
| --- | --- |
| `ISMVL2027/` | reference models, Verilog, check scripts, logs and results behind the paper; start with `ISMVL2027/README.md` |

Reproduce the checks:

```
cd ISMVL2027
pip install numpy yowasp-yosys
python3 run_all.py
```

The summary ends with `ALL PASS` only if every script ran and every check passed; `--quick` skips the scripts that need
Yosys and ends with `PARTIAL PASS`.

Not covered: area, delay or power after technology mapping, register-file or cache implementations, and any physical
optical device.

Licence: not yet chosen.
