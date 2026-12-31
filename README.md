# Interaction of a dent and a corrosion patch in compressed tubular braces

Models, scripts and results behind the paper "Interaction of a Dent and a Corrosion Patch in Axially Compressed Tubular Braces of Ageing Offshore Jackets".

## Contents

| Folder | What it holds |
|---|---|
| `config` | Baseline brace and case table (`cases.csv`) |
| `workbench/lib` | Scripts that build, run and read the Ansys models |
| `workbench/production`, `workbench/validation` | Exported results of each run: settings and summary (`.json`), load curves, nodal positions and displacements |
| `solver_input` | Ansys solver input of each run (`.dat.gz`) |
| `matlab` | Analysis and graphs |
| `figures` | Figures of the paper; `figures/ansys` holds pictures and nodal exports from Ansys Mechanical |
| `validation` | Published test data and the comparison with the model |
| `results` | Result tables, uncertainty, screening rule, and a script that recomputes the numbers in the paper |

Case names: `D10_C50_S200_P180_m48` is a dent of 0.10D, a patch half the wall deep, 2.00D from the dent, on the opposite side (180 degrees), with 48 elements around the tube. `D00` means no dent. `BOW` runs have a bow but no dent. `INTACT` and patch-only cases are in `REF_m48.json`.

## Rebuild the tables and figures (no Ansys needed)

Needs MATLAB R2024b and Python 3 (Pillow only for the picture panels). From this folder:

    cd matlab, run_all              % in MATLAB: tables and graphs, about 2 minutes
    python results/uncertainty.py
    python results/screening_rule.py
    python results/claims/check_claims.py

The last script compares 101 numbers from the paper with the result files.

## Solve a case again

Needs Ansys 2026 R1 on Windows. `workbench\lib\run_prod.ps1 -Mesh 48 -Ids D10_C50_S000_P000` builds and solves one case (about 20 minutes on 16 cores, about 2.5 GB). The files in `solver_input` are the inputs that Ansys Mechanical wrote. They are kept as a record of every setting; we have not run them outside Mechanical.

In some files `<ROOT>` replaces the folder of this project on the original computer.

## Not included

- Ansys result files (`.rst`), about 176 GB. The scripts above recreate them.
- The published reports and papers used for validation. `validation` gives the values taken from them; the paper gives the sources.

## Licence

Scripts: MIT (`LICENSE`). Data, solver inputs and figures: CC BY 4.0 (`LICENSE-DATA.md`).

## Known limit

The model overestimated two tested tubes with both a dent and wall loss by 10% and 20%. The results are comparisons within one brace and not predictions of the strength of a real one.
