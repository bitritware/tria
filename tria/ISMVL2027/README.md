# TRIA verification package

Executable models and exhaustive checks for the paper *TRIA: A Mode-Switched Dual-Chain Architecture for Binary and
Balanced-Ternary Computing* (ISMVL 2027 submission). The verification and cost figures of the paper come from here.

    pip install numpy yowasp-yosys     # Yosys is needed only by v04, v06 and v13
    python3 run_all.py                 # all checks, about a minute;  --quick skips the Yosys scripts

Exit status 0 means every script ran and every check passed; 1 means a check failed; 2 means nothing failed but a script was
skipped (`--quick`, or no Yosys found), and the summary then reads `PARTIAL PASS`. Logs and JSON results are written to `results/`,
together with `results/environment.txt` (Python, numpy and Yosys versions; the optimized figures use `abc -g simple`). The committed
copies there are the runs quoted in the paper. `run_all.py` finds a Yosys command (`yowasp-yosys`, `yosys`, or the `yowasp_yosys` module)
and passes it to every script through the environment variable `TRIA_YOSYS`.

| script | paper ids | checks | what it covers |
|---|---|---|---|
| `verify/v04_verify.py` | V1-V13 (printed S1-S13) | 47 | raw states and readings, ZIB/UNZIB, Chai operators, SUM/CRY adder, C9 netlist on raw BIDs, optical geometry, numerals |
| `verify/v06_verify.py` | V14-V20 | 34 | XY3 ids and 2-to-3 ports, G3 table, T9ID decode and C9, dual-adder digit and ripple, gate counts, SHIFT |
| `verify/v07_verify.py` | V21-V22 | 17 | readings c,d,e,f,q and Combine; numerals 0t, 0c, 0k, 0s |
| `verify/v08_verify.py` | V23-V24 | 10 | XY3 id readings (subset versus port pattern) in C9; one element and its 90-degree copy in one plane |
| `verify/v09_verify.py` | V25-V28 | 19 | XY3 polarity schemes and C9 selectors; ZIB (fx,fy) realisations; T9ID words; order of combine and add; leading-digit comparison |
| `verify/v10_verify.py` | V29, V36 | 26 | optical 2-to-2 as Combine; fixed-input NOT and ANT; NOT versus ANT; shifts on a Z word; Combine on words; the eight port patterns of the 2-to-3 element; Hexa glyph codes (64 glyphs onto 27 values) |
| `verify/v11_verify.py` | V30 | 16 | raw 11 and raw 00 as non-canonical states: normalizations N1 and N2, XY3 selectors, C9 on all 16 raw operand pairs for both schemes (with, without, with the wrong and with one-operand normalization), range of 9 digits |
| `verify/v12_verify.py` | V31 | 5 | the seven Chai operators as compact chain-pair forms (f_x, f_y): equal to the definitions on the nine canonical pairs, NOT and ANT, equal to the supplement sums of products, results never raw 11 |
| V32 | dual-adder cost after each stage; the last cut equals tria_add.v | v13 |
| V33 | the adders after ABC optimization (404+42inv/56, 332+37inv/29, 42/17, 72/29), equivalence by SAT | v13 |
| V34 | right shift in D-mode is rounding to nearest; the digit identity needs the result combine; the worked addition 1+4 | v13 |
| V35 | the SUM/CRY ripple adder netlist adds correctly on all raw operands, N=3 and 5 | v13 |
| V37 | the sign of A-B is the sign of its leading non-zero digit only if the final carry digit is included; all raw pairs, N=4 | v13 |
| V38 | matched alternative (`add_chai_dual`: SUM/CRY adder + two binary adders + the Zctrl selection of `tria_add`): SAT-equivalent to `tria_add` in both modes, N=9; 697/0/78 as written, 489/37/31 after ABC | v13 |
| `verify/v13_verify.py` | V32-V38 | 12 | stage-by-stage cost of the dual adder; the adders after ABC, SAT-checked; right shift as rounding; need for the result combine; the worked addition; function of the SUM/CRY adder netlist; the sign of A-B; the matched SUM/CRY alternative |

In total 186 checks. `rtl/` holds the Verilog models (`bid_chai.v`: Chai operators
and C9; `adder.v`, `tria_add.v`: ripple adders and the dual adder; `cmp_sub.v`, `ops_pn.v`: helpers). Reference models are
Python integers or the sign-polynomial definitions and share no table with the RTL; netlists are elaborated to primitives
(no ABC, except the optimized figures of v13) and evaluated bit-parallel; random vectors use fixed seeds.

`supplement/` holds the supplement to the paper: `tria_ismvl2027_v1_supplement.pdf` (full code tables, numerals, operator forms, adder trace, optics
ports, the list of all checks) and `make_supplement.py`, which generates `tria_ismvl2027_v1_supplement.tex` from the definitions, asserts each table
against the statements of the paper, and reads the check list from `results/`. Rebuild from inside `supplement/` with `python3 make_supplement.py`
and `pdflatex tria_ismvl2027_v1_supplement.tex` (run it twice); the generator needs no Yosys.

Not covered: area, delay or power after technology mapping, any cache or register-file implementation, and the optical
element beyond its logic table and port coordinates.

## Check ids

Ids are local to this package. Sub-letters (`a`, `b`, ...) are the lines of one id in the logs. Check counts in the table above are
per script; one id can have several PASS lines.

| id | claim | script |
|---|---|---|
| V1 | four raw states, readings d=x-y, c=x+y, optical outputs of the 2-to-3 element | v04 |
| V2 | ZIB/UNZIB lossless: all 4,096 chain pairs (n=6), 20,000 random up to n=64 | v04 |
| V3 | P/N projection keeps V and is many-to-one | v04 |
| V4 | Zctrl and operations never change the source registers | v04 |
| V5 | SHIFT in both modes, unequal shifts, Z-word shift by 2k bits | v04 |
| V6 | Chai operators SYN, DIF, OR, XOR, AND, NOT, ANT: netlist equals the arithmetic definition on 16 raw pairs; identities | v04 |
| V7 | SUM, CRY and a+b = SUM+3 CRY | v04 |
| V8 | ripple ADD of SUM/CRY digits on all 59,049 pairs (n=5); carry-save pair | v04 |
| V9 | MUL and MAC from AND terms | v04 |
| V10 | C9 netlist on raw BIDs: 2^18 T9ID words x 4 x 4 operands = 4,194,304 vectors; selectors one-hot for all four raw A | v04 |
| V11 | symmetry orbits of the 19,683 functions (2,862 under the order-8 group); no storage saving | v04 |
| V12 | optical geometry: five ports on one circle, path differences, Pythagorean radius identity | v04 |
| V13 | numerals 0t, 0c, 0k | v04 |
| V14 | XY3: eight ids, 2-to-3 ports, O = NOR(T,R,I) | v06 |
| V15 | G3: 64 ordered XY3 pairs onto 27 vectors; G3ID range -13..13 | v06 |
| V16 | T9ID decoding; C9 gives 19,683 distinct functions; seven named words; combine in front of C9 | v06 |
| V17 | dual-adder digit on 64 inputs; value distribution 1,6,15,20,15,6,1; ripple and subtraction on all raw operands | v06 |
| V18 | gate-level dual adder equals the reference in both modes (N=3,4 exhaustive; N=9 10^6 random per mode) | v06 |
| V19 | gate and level counts: tria_add9 323/71, add_chai9 593/77, add_bin9 42/17, add_bin15 72/29 | v06 |
| V20 | SHIFT in B-mode and D-mode, equal and unequal counts | v06 |
| V21 | readings c, d, e, f, q of the four raw states; Combine | v07 |
| V22 | numerals 0t, 0c, 0k, 0s | v07 |
| V23 | two readings of an XY3 id; reading A with Combine equals the canonical C9; without Combine 106,434 of 314,928 differ | v08 |
| V24 | the 90-degree rotated element adds five distinct port positions on the same circle | v08 |
| V25 | XY3 polarity schemes 1 and 2 and their selectors; C9 equals the canonical function on canonical operands (2 x 177,147) | v09 |
| V26 | the nine (fx,fy) forms of the operators | v09 |
| V27 | T9ID words of the seven named operators | v09 |
| V28 | order of combine and add; word comparison by the leading non-zero digit | v09 |
| V29 | optical 2-to-2 element as Combine; NOT and ANT; shifts on a Z word; Combine on words; the eight port patterns | v10 |
| V36 | Hexa glyph = (xid, yid): segment k is XY3 id bit k; 64 glyphs onto 27 values, fibres 1/2/4/8; the 27 glyphs without a (1,1) digit | v10 |
| V30 | scheme-specific normalization (N1: 11 to 00, N2: 00 to 11), selectors on the non-canonical state, C9 on all 16 raw operand pairs x 19,683 configurations in both schemes, range of 9 digits | v11 |
| V31 | the seven Chai operators as compact chain-pair forms (f_x, f_y) : equal to the definitions on the nine canonical pairs, to the V26 sums of products, results never raw 11 | v12 |
| V32 | dual-adder cost after each stage; the last cut equals tria_add.v | v13 |
| V33 | the adders after ABC optimization (404+42inv/56, 332+37inv/29, 42/17, 72/29), equivalence by SAT | v13 |
| V34 | right shift in D-mode is rounding to nearest; the digit identity needs the result combine; the worked addition 1+4 | v13 |
| V35 | the SUM/CRY ripple adder netlist adds correctly on all raw operands, N=3 and 5 | v13 |
| V37 | the sign of A-B is the sign of its leading non-zero digit only if the final carry digit is included; all raw pairs, N=4 | v13 |
| V38 | matched alternative (`add_chai_dual`: SUM/CRY adder + two binary adders + the Zctrl selection of `tria_add`): SAT-equivalent to `tria_add` in both modes, N=9; 697/0/78 as written, 489/37/31 after ABC | v13 |

V30 in words. A triple is (configuration, raw A, raw B); there are 19,683 x 16 = 314,928 per scheme. With the scheme's own normalization on both
operands, C9 equals the canonical function t9[d(A)][d(B)] in all of them. Without normalization 106,434 triples differ in each scheme (17,496 of
them leave the set {-1,0,+1}); none of them has two canonical operands. With the other scheme's normalization 180,792 differ (75,816 of them with two canonical operands). Normalizing only A leaves 64,152 wrong, only B 58,320.

Licence: not yet chosen. The Chai algebra is described in the author's separate manuscript.

Note: the `yowasp-yosys` build runs in a sandbox that does not see a package placed under `/tmp` (it reports `File ... not found`); extract the package elsewhere, or use a native `yosys` (the runner picks one up automatically).
