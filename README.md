# Detecting Scientific Conflicts with Prompting

This Python project compares two prompting strategies across three scientific paper pairs. The gold labels are the references for later evaluation.

| Folder | Purpose |
| --- | --- |
| `papers/pair1/`, `papers/pair2/`, `papers/pair3/` | The source PDFs, kept locally. |
| `gold_labels/` | Manually reviewed reference answers for evaluation. |
| `inputs/` | The paper text shared by both strategies. |
| `prompts/` | The zero-shot and structured templates. |
| `outputs/` | Model responses and run metadata. |
| `evaluation/` | Final scores, analysis, and evidence-reference errata. |

## Configure and run

From the repository root in PowerShell, create a virtual environment and install the dependencies. The recorded run used Python 3.15.2. If the environment already exists, skip its creation. Copy the configuration template only if you do not already have a local `.env` file.

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
if (-not (Test-Path .env)) { Copy-Item .env.example .env }
```

Open `.env` and set `OPENAI_API_KEY` to your own provider credential and `OPENAI_MODEL` to the exact model ID available to your account. Prefer a versioned model ID when your provider offers one. Set `OPENAI_BASE_URL` to the provider's OpenAI-compatible base URL (typically ending in `/v1`). The default is `https://api.openai.com/v1`. The provider must support Chat Completions with text input and output. Environment variables already set in your shell take precedence over `.env`. Git ignores `.env`.

To reproduce the recorded run, set `OPENAI_MODEL=openai/gpt-oss-20b` and `OPENAI_BASE_URL=https://api.groq.com/openai/v1` in the repository-root `.env`. Use your own Groq API key as `OPENAI_API_KEY`. To try another compatible provider, change all three values to that provider's settings.

After following the output-preservation instructions below, run:

```powershell
.\.venv\Scripts\python.exe main.py
```

## Outputs and reproducibility

For each pair the runner sends the same prepared paper text with each template. It saves valid responses verbatim as `outputs/pair1_zero_shot.json`, `outputs/pair1_structured.json`, and the corresponding filenames for pairs 2 and 3. Responses that fail JSON or field validation are saved verbatim as `.invalid.txt` files. API failures are reported in the terminal and recorded separately in `outputs/run_metadata.json`. A run with any failures exits with status 1.

The metadata records the requested model, the response model reported by the provider, generation settings, and each request's outcome. Both strategies use provider defaults for optional generation parameters such as temperature and token limits. Exact model responses may vary between runs. The submitted run metadata also records the provider and API base URL. To reproduce the run, use a separate clone and move its saved run files out of `outputs/` before running `main.py`. The runner refuses to overwrite an existing run. Keep the submitted copy of the original results intact.

## Prepared input texts

Each file in `inputs/` contains the original abstract for each paper in its pair, with titles and publication years. Ranehill et al. (2015) has no separate abstract, so `inputs/pair1.txt` uses and labels the two opening paragraphs before Method.

## Source papers

The full articles are available at these direct PDF links. The runner uses the included `inputs/` files. Download the PDFs for source verification or later assignments.

| Pair | Paper A | Paper B |
| --- | --- | --- |
| 1 | [Carney et al. (2010)](https://www.bu.edu/wgs/files/2014/12/Carney-et-al.-2010-PowerPosingAffectsNeuroendocrineHormones.pdf) | [Ranehill et al. (2015)](https://www.zne.uzh.ch/dam/jcr%3Ae5fc4c3c-d50e-4aa9-96ab-4389e426d20d/%20Psychological%20Science-2015-Ranehill-0956797614553946.pdf) |
| 2 | [Kidd and Castano (2013)](https://www.emanuelecastano.org/wp-content/uploads/2015/12/KiddCastano2013.pdf) | [Panero et al. (2016)](https://gwern.net/doc/culture/2016-panero.pdf) |
| 3 | [Wei et al. (2022)](https://arxiv.org/pdf/2206.07682) | [Schaeffer et al. (2023)](https://papers.neurips.cc/paper_files/paper/2023/file/adc98a266f45005c403b8311ca7e8bd7-Paper-Conference.pdf) |

The final deliverables are the [two-page report](assignment_1_report.pdf), [final scores](evaluation/results.csv), [evaluation analysis](evaluation/analysis.md), and [evidence-reference errata](evaluation/gold_label_errata.md).
