# Release and calibration calculations

Run Reproduce.py from the package root. To inspect individual stages, change to Check/Evidence/Decision in a completed copy. Use CPython 3.12 with assertions enabled. All paths are relative to these files. Inputs are grouped and do not require a remote repository.

| File | Computation | Source or output |
| --- | --- | --- |
| Model.py | Minimum d, turnover, price hull, interpolation and staffing checks | Frontier.csv and Strength.csv |
| Theory.py | Small shifted families, matroids, endpoints, unbounded example | Standard output |
| Forecast.py | Refit date coefficients and check integer decision totals | Moments, Linked and grade profiles to Roll |
| LinkedInputs.py | Optional controlled upstream linkage | See ../../Inputs.md. Produces Linked, Thresholds, Recurrence, Moments, ForecastChecks, MatureWait, ByDate |
| Benchmark.py | Primary grouped and disaggregated timing audit | Times.csv and Machine.json |
| Stages.py | Individual steps, including preprocessing and peak working set | Stages.csv and Memory.csv |
| Ablation.py | Separate fixed-budget secondary utility tests | Ablation.csv |
| Intervals.py | Exact binomial intervals and audited sign bounds | Called by ../Bilateral/Deletion.py to write Finite.csv |
| Tables.py | Grouped joins, date, cohort and calendar omissions | Release, Omit, Years, ForecastTable |
| Display.py | Calibration and waiting-time plots plus extension numbering | Called once by ../Render.py after earlier plates |

ForecastChecks stores one row per screen and rule. Grade denotes the aligned integer score. Fine denotes the original logistic probability. Offset fits an intercept, slope fits both coefficients. Proxy multiplies the opening probability by a historical timely fraction. Joint predicts the event with the stated lead. K is capacity, M is the minimum turnover at D. Fixed and extra refer to Keep and Reselect. All dates use the original publication cutoff. Diagnostic AP and coverage require individual masks upstream. The grouped replay checks the saved totals and re-solves seven models for 194 screens. It cannot reconstruct the within-slot outcome ordering from marginal counts.

## Optional timings

Run python Benchmark.py --measure, python Stages.py --measure or python Ablation.py --measure separately on a disposable output copy. Timings and memory footprints depend on the machine. Each rewrites its own records. The primary solver cap is two seconds. The secondary component test has a nine-second process guard. Status and timed-out rows are retained. Memory.csv is an inclusive process peak on Windows. The replay checks stored measurements without re-running benchmarks. Restore the distribution before verifying checksums.
