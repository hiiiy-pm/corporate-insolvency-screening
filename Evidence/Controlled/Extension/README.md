# Controlled input programs for the two later dates

These programs document the row-level stage of the analysis. Run the public checks from the top-level README without this stage. To reproduce individual decisions the researcher needs the private panels, releases and earlier masks described in Controlled/README.md. No such records are included in this repository.

Use an isolated project directory with a working copy of Evidence and a sibling field directory. Copy the programs in this folder and Design.md into field. Put the prepared working directory for the earlier controlled layer on PYTHONPATH. It must provide batch, Screening, Prepare, Workflow, the indexed data sources, the dated 2026 registry and court updates, the April and October training panels and the earlier decision files. The variable w in batch.py points to the directory containing that script. Set HISTORY to the historical panel root for Archive.py. Set R2_LOCKS to the sealed monthly panel directory for Archive.py, Link.py and ScoreGrid.py. Supply the two original BPI releases in the locations used by External.py.

1. Use Panels.py, followed by Decide.py from field, before any linkage. The latter writes a local record of digests. The October Frequent singleton has no ranking choice.
2. Run Link.py with the frozen inputs. It checks cohorts, reads first rulings and checks their dates through a separate query before writing aggregate results. For the sensitivity grid use Flex.py and ScoreGrid.py after the primary test.
3. Archive.py tabulates the historical masks and required lead times. External.py reads the opening dates and the external workflow schedules. The files it exports contain group counts only.
4. Copy recurrent.py to the project directory beside Evidence and field, then run it with the original benchmark panels and first-run records accessible through batch.py. The output reruns/Checks.csv supplies Pipeline.csv. The repeated Scaling.csv supplies ScaleRepeat.csv.

All processing of case-level material belongs in private working storage. A fresh run produces its own timestamps, file digests and timings. The public Lock.json records the original run.
