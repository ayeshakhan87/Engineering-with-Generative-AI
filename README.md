# Detecting scientific conflicts with prompting

Assignment 1 of Engineering with Generative AI (winter semester 2026/27). The experiment compares direct zero-shot prompting and a structured comparison on three approved scientific paper pairs.

## Inputs

Use Python 3.10+ and Poppler's `pdftotext`. Put the six local PDFs in `Research_papers/` with filename prefixes `1A - `, `1B - `, through `3B - `. The DOI or source link, full authorship, and evidence locators are in `gold_labels/`. The project excludes the downloaded PDFs and email from Git.

The runner extracts the abstracts for five papers and the summary paragraphs preceding the Method section of Ranehill et al., which has no separately labeled abstract. Both strategies use the same normalized passages for a given pair. The runner sends the passage and prompt only. The evaluator reads the gold labels separately.

```text
python run.py --check-inputs
```

If Poppler is outside PATH, add `--pdftotext "C:/path/to/pdftotext.exe"`.

## Run the experiment

Serve an instruction-tuned model on an OpenAI-compatible chat-completions endpoint that accepts JSON-object mode. For example, start a local llama.cpp server with `llama-server -m model.gguf --alias conflict-model -c 4096 --port 8080`. Use the same model for all six calls.

```text
python run.py --model conflict-model --output-dir outputs
```

Set `--base-url` for a different endpoint and set `OPENAI_API_KEY` in the environment if needed. The runner requests temperature zero and saves the parsed response for each pair and strategy. It records malformed replies with an `.invalid.txt` suffix. Use a fresh output directory for each run and record the precise model, version, quantization (if applicable), and runtime alongside the scores.

## Evaluate

Fill the six rows in `ratings.csv` using the reference answers and the actual model responses. Mark the claim `yes` if it identifies the same disputed outcome and direction as the reference. Rate explanations from 1 to 5: 1 is wrong, 2 has a major error, 3 captures the contrast with a material omission, 4 gives a correct comparison with a minor omission, and 5 is as informative and precise as the reference. Record the reasoning in the notes column. Run:

```text
python evaluate.py --outputs outputs
```

Conflict type is scored by exact category match. Document one observed error with the model's wording, the relevant source evidence, and a plausible explanation. Missing or invalid responses are recorded separately from scientific errors.

The three gold labels are AI-assisted drafts for student review. The local project currently has no scored model runs.
