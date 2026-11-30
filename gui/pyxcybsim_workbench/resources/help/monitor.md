# Datasets, metrics and plots in the Monitor

The Monitor workspace shows results: those of the last executed experiment, and notebook
outputs you capture.

## After executing an experiment

The Monitor fills with these tabs:

| Tab | Shows |
|---|---|
| **Overview** | What ran, and where the results are stored — *in memory until explicit Save Artifacts* |
| **Datasets** | Each dataset the experiment declares, as a table |
| **Metrics** | Each metric table |
| **Summaries** | Each summary table |
| **Plots** | A plot of the chosen table: pick the plot, the X and Y columns, and line or scatter |
| **Provenance** | Where the result came from |

Tables show up to 500 rows. The counters at the top — *Artifacts*, *Datasets*, *Metrics*,
*Summaries* and *Plot recipes* — tell you at a glance what the run produced.

## Discuss a result with the Assistant

Select a result table under **Datasets**, **Metrics** or **Summaries** and click
**Add to Assistant Sources**. In **Sources**, inspect or remove the selected table.
Use **Context Preview** to see the rows and fields included in your prepared
question. The selection is bounded independently of the table viewer.
For an existing CSV, TSV or supported external record, attach the file through
Sources. See [Using the Assistant](assistant-installed.md) for how to read the
provenance and authorize a Send.

## Save the results

1. Press **Save Artifacts**.
2. Choose the folder and an export name. The default folder is
   `.pyxcybsim\workbench_exports\` in the project root, with a new, time-stamped subfolder for
   each save.
3. Choose a format for datasets, metrics and summaries — `csv`, `xlsx`, `mat` or `json` — and
   for plots, `png` or `svg`.

The export writes the tables, the plot images and a manifest that lists them
(`manifest.json`, or `notebook_outputs_manifest.json` for notebook captures). An
**Export** tab then lists the written files, and **Reveal Export** opens the folder in File
Explorer. The `xlsx` format needs the optional `openpyxl` package.

## Notebook outputs

In Advanced mode you can send notebook outputs to the Monitor with **Capture All** in the
notebook toolbar, or **Capture** on a single cell. The Monitor then shows *Notebook Outputs*,
*Notebook Plots* for images, and *Provenance*, with selectors for the notebook and cell.
**Clear Notebook** removes them. Save Artifacts works for captures too. See
[notebooks and scripts](notebooks-scripts.md).

## The Monitor menu

The **Monitor** menu items are not active in this release; use the Monitor tabs directly.

## Further reading

The PyxCybSim book, chapter *Dosing events, input compilation, and pharmacometric datasets*,
defines the dataset kinds, and chapter *Pharmacokinetic Metrics* defines the metrics. PKNCA
tables are covered in [R and PKNCA workflows](r-pknca.md).
