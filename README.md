# OmniAudit

**On the Sensitivity of Audio-Visual Evaluation to Input Protocols in Omni Models**

Zhenghao Kong · Shanghai Jiao Tong University · CS3339 research project, 2026

[Project Page](https://zhkong923.github.io/omni-audit/) · [Video](https://zhkong923.github.io/omni-audit/#film39) (site update pending deployment) · [Paper](publications/paper.pdf) · [Supplement](publications/supplementary.pdf)

[Paper source](report/main.tex) · [Supplement source](report/supplementary.tex) · [Analysis code](src/benchmark) · [Offline example](examples/offline.py) · [Results](results/contrasts.csv)

OmniAudit examines how the way audio and video are supplied changes measured performance in three omni-model APIs. What happens if the video stays intact and the system also receives its soundtrack as a WAV file?

On 84 DAVE items across three systems, accuracy rose from **87/252 to 170/252**. The paired gain was **32.94 percentage points** (95% source-cluster interval 25.0 to 40.9). All three systems improved on regular questions. On questions where every candidate was wrong, correct rejections fell for X, held steady for Y and rose for Z.

| What changed? | What the comparison measures |
| --- | --- |
| Swap two conflicting sounds between the video and WAV | Selections of the tagged sound rose from 5/432 to 423/432. Weak recognition from video alone limits claims about conflict resolution. |
| Extend a synthetic scene from 12 to 36 seconds | Accuracy fell by 20.60 points with descending sweeps and 1.16 with steady tones. The manipulation also shifts target time. |
| Supply explicit quarter boundaries | Accuracy rose by 29.17 points on synthetic tones. On 96 selected natural recordings, a different task showed a 7.29-point mean gain. The prespecified test for X was inconclusive (p = 0.405). |

These results describe the tested APIs and settings. The [protocol guide](docs/protocols.md) explains item reuse, failure handling and the role of deployment costs.

## Run locally

Use Python 3.13 in a fresh environment. Activate with `source .venv/bin/activate` on Unix or `.venv\Scripts\Activate.ps1` in PowerShell after creating it.

~~~sh
python -m venv .venv
~~~

After activation, run the following from the repository root.

~~~sh
python -m pip install -r requirements.txt
python -m pip check
python -B -m examples.offline
python -B -m unittest discover -s tests
python -B -m unittest discover -s tools/quarter
python -B scripts/check_links.py
~~~

The example takes seconds on a CPU. It starts with `Synthetic oracle | 96 pairs | 96/96 in each arm | 0.00 pp` and checks seven aggregate contrasts. No credentials or dataset downloads are needed. The oracle is a scoring check using generated labels.

See [reproduction and data access](docs/reproduction.md), [Quarter](tools/quarter/README.md) and [PDF build instructions](report/README.md). The public edition omits course responses, benchmark imagery and individual examples. It supports arithmetic checks, synthetic scoring and analysis of locally supplied outcomes.

## Citation and acknowledgments

~~~bibtex
@misc{kong2026omniaudit,
  author = {Kong, Zhenghao},
  title = {On the Sensitivity of Audio-Visual Evaluation to Input Protocols in Omni Models},
  year = {2026},
  howpublished = {Research report and accompanying software},
  url = {https://github.com/zhkong923/omni-audit}
}
~~~

We thank the creators of OmniVideoBench, MMAU, DAVE, EPIC-KITCHENS and ESC-50. See the [bibliography](report/references.bib) and [rights notice](NOTICE.md). No open-source license has been granted for the original project materials.
