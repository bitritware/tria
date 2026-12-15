# TRIA — ISMVL 2027 submission archive

This directory preserves the executable models, RTL, verification package, result records, and supplementary-source generator prepared for the manuscript *TRIA: A Mode-Switched Dual-Chain Architecture for Binary and Balanced-Ternary Computing*, submitted to the **2027 IEEE International Symposium on Multiple-Valued Logic (ISMVL 2027)**.

This is a version-specific submission archive. It is not a statement that the paper has been accepted or published. Later TRIA development should be recorded in a separately versioned directory or release rather than silently replacing this snapshot.

## 1. Reproduce all checks

Requirements: Python 3.9 or newer, NumPy, and Yosys for scripts v04, v06, and v13.

From the repository root:

```sh
cd tria/ISMVL2027
python3 -m pip install numpy yowasp-yosys
python3 run_all.py
```

The runner also accepts a native `yosys` executable on `PATH`. On macOS, a native package-manager installation is an alternative to the Python/WebAssembly build; verify availability with:

```sh
yosys -V
python3 run_all.py
```

The complete run comprises **186 checks** across nine scripts. Exit status and summary:

- `0`: every script ran and every check passed; the summary ends with `ALL PASS`.
- `1`: at least one check failed.
- `2`: no check failed, but one or more scripts were skipped; the summary reports `PARTIAL PASS`.

Use `python3 run_all.py --quick` only for the reduced run. It intentionally skips the Yosys-dependent scripts and is not a substitute for the complete run.

| Script | Paper/check IDs | Checks | Coverage |
|---|---|---:|---|
| `verify/v04_verify.py` | V1–V13 (printed S1–S13) | 47 | Raw BID states/readings, ZIB/UNZIB, Chai operators, SUM/CRY arithmetic, raw-BID C9 netlist, optical port geometry, numerals |
| `verify/v06_verify.py` | V14–V20 | 34 | XY3 identifiers and ports, G3 table, T9ID/C9, dual-adder arithmetic, ripple behavior, gate counts, shifts |
| `verify/v07_verify.py` | V21–V22 | 17 | BID readings and Combine; numeral encodings |
| `verify/v08_verify.py` | V23–V24 | 10 | XY3 readings in C9; rotated element and port positions |
| `verify/v09_verify.py` | V25–V28 | 19 | XY3 polarity schemes/selectors, operator forms, T9ID words, combine/add order, leading-digit comparison |
| `verify/v10_verify.py` | V29, V36 | 26 | Optical 2-to-2 Combine, NOT/ANT, shifts, port patterns, Hexa glyph codes |
| `verify/v11_verify.py` | V30 | 16 | Raw 00/11 handling, scheme-specific normalization, C9 selectors, raw operand pairs |
| `verify/v12_verify.py` | V31 | 5 | Seven Chai operators as chain-pair forms |
| `verify/v13_verify.py` | V32–V38 | 12 | Dual-adder stages/costs, ABC-optimized netlists and SAT equivalence, rounding, addition trace, SUM/CRY netlist, comparison, matched alternative |
| **Total** | **V1–V38** | **186** | |

The IDs are local to this package. Sub-letters in logs are multiple checks belonging to one paper ID.

## 2. Package contents

| Path | Purpose |
|---|---|
| `rtl/` | Verilog reference/implementation models: BID and Chai operators, C9, binary and balanced-ternary adders, comparison/subtraction helpers, and adder stage cuts |
| `verify/` | Python reference models, exhaustive checks, and bit-sliced netlist evaluation |
| `results/` | JSON results, per-script logs, `summary.json`, and `environment.txt` |
| `build/` | Generated intermediate files and selected result snapshots |
| `supplement/` | Self-contained `make_supplement.py`, synchronized `he_ro_macros.tex` reference copy, and generated standalone supplementary LaTeX source |
| `run_all.py` | Runs the verification scripts and writes the current summary/environment records |

The reference models are computed independently of the RTL tables. The scripts use fixed seeds for randomized vectors and print their check results into `results/`.

## 3. Supplementary material generation

After a complete verification run, regenerate the supplementary LaTeX source from the current results:

```sh
cd tria/ISMVL2027/supplement
python3 make_supplement.py
pdflatex -interaction=nonstopmode -halt-on-error tria_ismvl2027_v1_supplement.tex
pdflatex -interaction=nonstopmode -halt-on-error tria_ismvl2027_v1_supplement.tex
```

Review the generated source and PDF before committing them. The source generator includes assertions for the generated tables and reads the check inventory from `../results/`. A generated supplement must therefore be synchronized with the result files from the same run.

The source and results currently tracked in this repository may represent an earlier execution environment. After a new complete run, commit the regenerated `results/` records and supplement source together so the repository's summary, environment, logs, and supplementary inventory describe the same run.

## 4. Supplementary reference tables

The Hexa raw code notation is `qode[3]`: three four-valued BID positions (three (q) digits), giving (4^3=64) raw states in six stored bits. In coupled mode (`Zctrl=1`), the same three positions are read by (d=x-y) as `chai[3]`, three Chai values in I/O/T order. Their G3ID is F(I)+3F(O)+9F(T), with the I, O, T positions weighted 1, 3, 9, respectively, ranging from -13 to +13. The suffix `[3]` means three BID positions, not three bits.


The Supplement includes the complete eight-function XY3 basis table, the 27-function G3 catalogue, the 64-code Hexa mapping, and the HE/KodE and RO/KodZ 64-state glyph atlases. The XY3 table is evaluated on the canonical states T, O, I; raw BID `11` is normalized by Combine to `00` in scheme 1. The HE and RO atlases document six-bit segment renderings and their byte prefixes (`0x80` and `0xC0`); they do not assert phonetic assignments, historical origins, or physical optical realization.

The HE/RO TikZ renderer is embedded directly in `supplement/make_supplement.py`; generation does not require `he_ro_macros.tex` to exist beforehand. Running the generator also exports a synchronized `he_ro_macros.tex` copy for reuse by the main manuscript. The generated Supplement `.tex` embeds the macros and compiles independently.

## 5. Verification boundaries

The checks establish the stated finite-domain properties and the behavior of the supplied RTL/netlist models over the enumerated or sampled input spaces. They do not establish physical chip area, timing, or power after technology mapping; register-file/cache implementation; fabrication or silicon measurements; or experimental operation of an optical device. Optical checks are limited to the logical table and port-coordinate model described in the package.

## 6. Manuscript and citation

The main manuscript PDF and compiled supplementary PDF are maintained as release artifacts; the tracked LaTeX sources and generator are the editable sources of record. The manuscript was submitted to ISMVL 2027; do not describe it as accepted or published unless that status changes.

Project-level citation metadata is in [`../CITATION.cff`](../CITATION.cff). For citation of the Chai algebra used by TRIA, see the [Chai repository](https://github.com/bitritware/logic/tree/master/chai) and its [Zenodo record](https://zenodo.org/records/25173446). Chai citation and licensing information does not replace TRIA's own citation and rights notice.

## 7. License and rights

See [`../LICENSE`](../LICENSE). No general open-source license is currently granted for TRIA. The RTL, software/verification source, result data, manuscript, supplementary material, and any patent rights have distinct scopes; do not infer a patent license or publication-material reuse permission from access to this archive.
