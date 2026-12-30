# Screening on 26 April and 12 October 2026

Run these programs from Evidence/Controlled/Extension in a private copy of the full Evidence directory. Complete the [monthly screening steps](../README.md) first. Add the absolute paths of Evidence/Controlled and Evidence/Original/Code to PYTHONPATH. Keep the scripts in their supplied directories so they can find the input panels and write grouped results to Evidence/Extension.

Use the six April and October training cohorts and the October benchmark records under Evidence/Controlled. Set HISTORY to the historical panel root described in [Inputs.md](../../../Inputs.md). Archive.py, Link.py and ScoreGrid.py read the 18 sealed monthly panels in Evidence/Controlled/panels_month by default. Set MONTHLY_PANELS to their absolute location if stored elsewhere.

1. Run Panels.py and then Decide.py before linking outcomes. The scripts save the intake panels, assignments and SealMonth.json in the local panels_month directory. The October Frequent singleton has no ranking choice.
2. Run Link.py to verify the files, link the first rulings and check their dates independently. It writes the local run's Lock.json to the working Evidence/Extension directory. Keep the archived record separate. For the sensitivity grid, run Flex.py and then ScoreGrid.py.
3. Run Archive.py to tabulate the historical masks and lead times. It checks the monthly files against Evidence/Update/SealMonth.json. External.py reads the opening dates and the workflow logs from Evidence/Controlled/bpi12.xes.gz and Evidence/Controlled/bpi17.xes.gz.
4. Run recurrent.py here with the benchmark panels and original run records accessible through batch.py. The outputs reruns/Checks.csv and scaleagain/Validation/Scaling.csv supply Pipeline.csv and ScaleRepeat.csv, respectively.
