"""Run the same input passages through both prompting strategies."""

import argparse
import json
import os
from pathlib import Path
import re
import subprocess
import unicodedata
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parent
STRATEGIES = ("zero_shot", "structured")
PASSAGES = {
    "1A": ("Humans and other animals express power", "Keywords"),
    "1B": ("We conducted a conceptual replication study", "Method"),
    "2A": ("Understanding others’ mental states", "The capacity to identify"),
    "2B": ("Fiction simulates the social world", "Keywords:"),
    "3A": ("Scaling up language models has been shown", "1 Introduction"),
    "3B": ("Recent work claims that large language models", "1 Introduction"),
}
FIELDS = {"conflicting_claim", "conflict_type", "explanation"}
TYPES = {
    "contradictory_results", "methodological_disagreement", "replication_failure",
    "definition_scope_mismatch", "effect_size_disagreement", "outdated_information",
}


def paper_passage(paper_id, pdftotext):
    matches = sorted((ROOT / "Research_papers").glob(f"{paper_id} - *.pdf"))
    if len(matches) != 1:
        raise ValueError(f"Expected one PDF named {paper_id} - *.pdf")
    raw = subprocess.check_output(
        [pdftotext, "-f", "1", "-l", "2", "-raw", "-enc", "UTF-8", str(matches[0]), "-"],
        encoding="utf-8",
    )
    start, end = PASSAGES[paper_id]
    _, found_start, remainder = raw.partition(start)
    passage, found_end, _ = remainder.partition(end)
    if not (found_start and found_end):
        raise ValueError(f"Could not locate passage in {matches[0].name}")
    passage = re.sub(r"(?<=\w)-\s*\n\s*(?=[a-z])", "", start + passage)
    return " ".join(unicodedata.normalize("NFKC", passage).split())


def prompt_for(strategy, a, b):
    instruction = (ROOT / "prompts" / f"{strategy}.txt").read_text(encoding="utf-8").strip()
    contract = (ROOT / "prompts" / "output_contract.txt").read_text(encoding="utf-8").strip()
    return f"{instruction}\n\n{contract}\n\nPaper A\n{a}\n\nPaper B\n{b}"


def call_model(base_url, model, prompt):
    payload = {
        "model": model, "messages": [{"role": "user", "content": prompt}],
        "temperature": 0, "max_tokens": 450,
        "response_format": {"type": "json_object"},
    }
    headers = {"Content-Type": "application/json"}
    if api_key := os.environ.get("OPENAI_API_KEY"):
        headers["Authorization"] = f"Bearer {api_key}"
    request = Request(f"{base_url.rstrip('/')}/chat/completions",
                      data=json.dumps(payload).encode(), headers=headers)
    with urlopen(request, timeout=180) as response:
        return json.load(response)["choices"][0]["message"]["content"]


def parse_output(raw):
    result = json.loads(raw)
    if not isinstance(result, dict) or set(result) != FIELDS:
        raise ValueError("Unexpected JSON fields")
    if any(not isinstance(value, str) or not value.strip() for value in result.values()):
        raise ValueError("Each field must be a non-empty string")
    if result["conflict_type"] not in TYPES:
        raise ValueError("Unknown conflict type")
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base-url", default="http://127.0.0.1:8080/v1")
    parser.add_argument("--model")
    parser.add_argument("--pdftotext", default="pdftotext")
    parser.add_argument("--check-inputs", action="store_true")
    parser.add_argument("--output-dir", type=Path, default=ROOT / "outputs")
    args = parser.parse_args()
    pairs = {
        pair: tuple(paper_passage(f"{pair}{letter}", args.pdftotext) for letter in "AB")
        for pair in (1, 2, 3)
    }
    if args.check_inputs:
        for pair, (a, b) in pairs.items():
            print(f"Pair {pair}: {len(a.split())} words from A, {len(b.split())} from B")
        return
    if not args.model:
        parser.error("--model is required to run an experiment")
    args.output_dir.mkdir(parents=True, exist_ok=True)
    for pair, (a, b) in pairs.items():
        for strategy in STRATEGIES:
            stem = f"pair{pair}_{strategy}"
            raw = call_model(args.base_url, args.model, prompt_for(strategy, a, b))
            try:
                result = parse_output(raw)
            except ValueError as error:
                (args.output_dir / f"{stem}.invalid.txt").write_text(raw, encoding="utf-8")
                print(f"{stem}: invalid model response ({error})")
                continue
            (args.output_dir / f"{stem}.json").write_text(
                json.dumps(result, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
            )
            print(stem)


if __name__ == "__main__":
    main()
