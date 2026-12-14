# TRIA

**TRIA** is a mode-switched dual-chain architecture for binary and balanced-ternary computing. This directory is the long-term TRIA project entry point; individual papers and research releases are kept in versioned subdirectories.

The current publication track is *TRIA: A Mode-Switched Dual-Chain Architecture for Binary and Balanced-Ternary Computing*, submitted to the **2027 IEEE International Symposium on Multiple-Valued Logic (ISMVL 2027)**. Submission does not mean acceptance or publication.

## Architecture overview

A **BID** digit stores a raw bit pair `(x,y)`, written `0b[yx]`. Its principal readings include

\[
d=x-y\in\{-1,0,+1\},\qquad c=x+y\in\{0,1,2\}.
\]

The mode control `Zctrl` selects how the two stored chains are interpreted:

- **B-mode:** the X and Y chains are treated as independent binary words.
- **D-mode:** each BID pair is read through the difference value `d=x-y` as a balanced-ternary digit.

The mode selection does not rewrite the stored pair. In D-mode, raw states `00` and `11` both have difference value zero, but they remain distinct raw encodings unless an explicitly defined normalization is applied. Encoding, reading, and normalization are therefore documented as separate operations.

The relation-function hierarchy is organized as follows:

- **XY3:** eight Boolean identifiers/functions used as the elementary building blocks.
- **G3:** 27 three-valued unary functions obtained from ordered XY3 pairs.
- **C9:** all \(3^9=19,683\) two-operand functions on the three-valued domain.

The arithmetic path includes the `SUM`/`CRY` decomposition and a dual-adder construction that combines binary-chain arithmetic with combine/translate stages. The project also includes compact chain-pair forms of the seven Chai operators used by the architecture.

## Relationship to Chai

TRIA is an architecture and implementation project; **Chai** is the separate signed three-valued algebra project. TRIA uses Chai operations and their chain-pair representations as part of its computational model. The Chai project, its manuscript, and its license are maintained separately:

- [Chai project repository](https://github.com/bitritware/logic/tree/master/chai)
- [Chai Zenodo record](https://zenodo.org/records/25173446)

A Chai citation or license does not automatically apply to TRIA materials.

## Current publication archive

The [`ISMVL2027/`](ISMVL2027/README.md) directory preserves the TRIA v1 verification package prepared alongside the ISMVL 2027 submission. It contains RTL, reference and verification scripts, machine-readable results, logs, and the supplementary-material source generator.

The currently tracked archive does not include the main manuscript PDF or a compiled supplementary PDF. The submitted manuscript and publication files are maintained separately from this code archive.

## Reproduce the verification

From the repository root:

```sh
cd tria/ISMVL2027
python3 -m pip install numpy yowasp-yosys
python3 run_all.py
```

A native Yosys installation on `PATH` is also supported. Confirm it with `yosys -V` before running the scripts. The Yosys-dependent checks are in v04, v06, and v13. The full run contains **186 checks**; the runner prints `ALL PASS` only when every script ran and passed. `--quick` skips the Yosys-dependent scripts and reports `PARTIAL PASS`, not a full verification pass.

See [the ISMVL 2027 archive README](ISMVL2027/README.md) for the script-by-script check map and detailed reproduction notes.

## What this package does not establish

The verification package checks finite models, RTL behavior, selected synthesized-netlist properties, and the structural gate/level counts reported in the manuscript. It does not establish post-technology-mapping area, delay, or power; a completed register-file or cache implementation; silicon fabrication or measurement; or experimental realization of an optical device. Optical checks in this package are limited to the stated logical functions and geometric/port-coordinate models.

## Project organization

```text
tria/
├── README.md
├── CITATION.cff
├── LICENSE
└── ISMVL2027/
    ├── README.md
    ├── rtl/                 Verilog models
    ├── verify/              reference models and checks
    ├── results/             result files, logs, and environment record
    ├── build/               generated intermediate data
    ├── supplement/          supplementary LaTeX source and generator
    └── run_all.py            verification runner
```

Future TRIA papers, implementation tracks, and releases should be archived as separate, versioned subdirectories rather than silently replacing the ISMVL 2027 snapshot.

## Citation and rights

Use [`CITATION.cff`](CITATION.cff) for project citation metadata. The current [`LICENSE`](LICENSE) is a rights notice: **no general open-source license is granted for TRIA at this time**. It also makes clear that copyright permission for source files is separate from patent rights and from the copyright or publisher terms applying to manuscript and supplementary publication materials.
