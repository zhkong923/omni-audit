# Reproduction levels

1. **Published totals.** Run `python -B -m examples.offline`. Each row of [contrasts.csv](../results/contrasts.csv) reports counts pooled over three systems. The denominator counts decisions. The gain is 100 times the change in count divided by that denominator. The exchange row measures selection. Other rows measure accuracy. See [protocols](protocols.md) for units and overlap. Aggregate counts cannot recover cluster intervals.
2. **Synthetic evaluation.** [Quarter](../tools/quarter/README.md) regenerates audio and tests normalization, pairing, missing answers and scoring. The offline example supplies the key as an oracle. It never invokes a model.
3. **New local analysis.** Supply a JSONL manifest with unique string question_id and video_id fields. Use one outcome per question and model (x, y, z) with question_id, model, status and correct. A valid record has status "valid" and boolean correct. Other statuses require null. Use source IDs as video_id to preserve clusters. Resolve repeats before analysis. Run the following on data you are authorized to process.

~~~sh
python -B -m scripts.summarize_paired --manifest data/manifest.jsonl --outcomes artifacts/processed/outcomes.jsonl --output artifacts/processed/summary.json
~~~

Use a new output filename. The summary reports common-valid comparisons, seed and input digests. For first-attempt scoring with invalid calls counted wrong see [end-to-end analysis](../src/benchmark/end_to_end_analysis.py). The [interaction routines](../src/benchmark/interaction_analysis.py) retain source grouping. The public regression fixtures use synthetic rows and an illustrative protocol digest.

## Data and limitations

Obtain OmniVideoBench, MMAU test-mini, DAVE EPIC and ESC-50 from their maintainers under the relevant terms. Consult the [paper references](../report/references.bib) and supplement Sections 1–6 for subsets, revisions and preprocessing. Match by source and question ID across revisions. The CLI requires derived inputs under the ignored directories shown above. Never put raw responses or keys in the checkout.

The public tree excludes the original service client, upload and scheduling scripts, restricted logs, annotation packets, raw recordings and course bundle. The historical ledger contains 32,658 attempts including 63 interface probes. The restricted replay accounts for 32,595 attempts outside those probes. Neither figure is a count of correct or parseable responses. Private checks of raw stratified counts and render requests require that archive. The public scripts do not reproduce those checks.

Plot tables under report are frozen aggregate inputs. LaTeX redraws the panels from them. The paper replaces two illustrations with a count chart and a channel diagram. Selected case details and contact information are omitted. These edits change layout. They leave the study denominators and inferential scope intact.
