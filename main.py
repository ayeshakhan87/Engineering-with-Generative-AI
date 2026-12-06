"""Run the six scientific conflict prompting requests."""

import json
import os
from pathlib import Path
import sys

from dotenv import load_dotenv
from openai import OpenAI, OpenAIError

ROOT = Path(__file__).resolve().parent
PAIRS = ("pair1", "pair2", "pair3")
STRATEGIES = ("zero_shot", "structured")
PLACEHOLDER = "{{paper_texts}}"
FIELDS = {"conflicting_claim", "conflict_type", "explanation"}
CATEGORIES = {
    "contradictory_results",
    "methodological_disagreement",
    "replication_failure",
    "definition_scope_mismatch",
    "effect_size_disagreement",
    "outdated_information",
}

# Omit optional generation parameters for compatibility with different models.
GENERATION_SETTINGS = {}


def load_client(root):
    load_dotenv(root / ".env")
    api_key = os.getenv("OPENAI_API_KEY", "").strip()
    model = os.getenv("OPENAI_MODEL", "").strip()
    base_url = os.getenv("OPENAI_BASE_URL", "").strip()
    if not api_key or not model:
        raise ValueError("Set OPENAI_API_KEY and OPENAI_MODEL in .env or the environment.")
    return OpenAI(api_key=api_key, base_url=base_url or "https://api.openai.com/v1",
                  max_retries=0), model


def request_completion(client, model, prompt):
    """Send one prompt using an OpenAI-compatible Chat Completions endpoint."""
    response = client.chat.completions.create(
        model=model,
        messages=[{"role": "user", "content": prompt}],
        **GENERATION_SETTINGS,
    )
    choice = response.choices[0] if response.choices else None
    content = (choice.message.content or choice.message.refusal or "") if choice else ""
    return content, response.model


def unique_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"Duplicate JSON key: {key}")
        result[key] = value
    return result


def nonempty_string(value):
    return isinstance(value, str) and bool(value.strip())


def validate_response(raw):
    answer = json.loads(raw, object_pairs_hook=unique_object)
    if not isinstance(answer, dict) or set(answer) != FIELDS:
        raise ValueError("Expected exactly conflicting_claim, conflict_type, and explanation.")
    if not nonempty_string(answer["explanation"]):
        raise ValueError("explanation must be a non-empty string.")

    claim, category = answer["conflicting_claim"], answer["conflict_type"]
    if claim is None and category is None:
        return
    if not nonempty_string(claim) or not isinstance(category, str) or category not in CATEGORIES:
        raise ValueError("Expected a claim and a listed conflict type, or null for both.")


def read_prompts(root):
    templates = {}
    for strategy in STRATEGIES:
        template = (root / "prompts" / f"{strategy}.txt").read_bytes().decode("utf-8")
        if template.count(PLACEHOLDER) != 1:
            raise ValueError(f"{strategy}.txt must contain exactly one {PLACEHOLDER}.")
        templates[strategy] = template

    for pair in PAIRS:
        papers = (root / "inputs" / f"{pair}.txt").read_bytes().decode("utf-8")
        if not papers.strip():
            raise ValueError(f"inputs/{pair}.txt is empty.")
        for strategy, template in templates.items():
            yield f"{pair}_{strategy}", template.replace(PLACEHOLDER, papers)


def run_experiments(client, model, prompts, output_dir):
    output_dir.mkdir(parents=True, exist_ok=True)
    metadata_path = output_dir / "run_metadata.json"
    if metadata_path.exists() or any(
        (output_dir / f"{name}{suffix}").exists()
        for name, _ in prompts
        for suffix in (".json", ".invalid.txt")
    ):
        raise ValueError("Move the previous run files out of outputs/ before starting a new run.")

    metadata = {
        "requested_model": model,
        "endpoint": "chat.completions",
        "generation_settings": GENERATION_SETTINGS,
        "generation_defaults": "Optional generation parameters are left to the provider.",
        "responses": [],
    }
    with metadata_path.open("x", encoding="utf-8") as file:
        json.dump(metadata, file, indent=2)

    failures = 0
    for name, prompt in prompts:
        record = {"request": name}
        try:
            raw, response_model = request_completion(client, model, prompt)
        except OpenAIError as error:
            status = getattr(error, "status_code", None)
            detail = f"{type(error).__name__} (HTTP {status})" if status else type(error).__name__
            record.update(status="api_error", error=detail)
            print(f"{name}: {detail}. Check credentials, base URL, model access, and connectivity.",
                  file=sys.stderr)
        else:
            record["response_model"] = response_model
            try:
                validate_response(raw)
            except ValueError as error:
                record.update(status="invalid_response", file=f"{name}.invalid.txt")
                print(f"{name}: {error} Raw response saved to {record['file']}.",
                      file=sys.stderr)
            else:
                record.update(status="valid", file=f"{name}.json")
            # Save the original response text, including its formatting.
            (output_dir / record["file"]).write_bytes(raw.encode("utf-8"))

        failures += record["status"] != "valid"
        metadata["responses"].append(record)
        metadata_path.write_text(json.dumps(metadata, indent=2) + "\n", encoding="utf-8")

    print(f"Saved {len(prompts) - failures} of {len(prompts)} responses as valid JSON.")
    return 1 if failures else 0


def main():
    try:
        prompts = list(read_prompts(ROOT))
        client, model = load_client(ROOT)
        with client:
            return run_experiments(client, model, prompts, ROOT / "outputs")
    except (OSError, ValueError, OpenAIError) as error:
        print(f"Cannot complete the run: {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
