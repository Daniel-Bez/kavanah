"""Import the collected examples into the training format and validate them against the schema."""

import json
from pathlib import Path

ROOT = Path(__file__).parent
RAW = ROOT / "data" / "raw" / "examples.json"
SCHEMA_PATH = ROOT / "schema_messaging.json"


def load_schema(domain):
    return json.loads((ROOT / f"schema_{domain}.json").read_text(encoding="utf-8"))


def validate_action(schema, action):
    """Return a list of problems; empty means the action is valid."""
    if not isinstance(action, dict):
        return ["response is not an object"]

    intent = action.get("intent")
    spec = schema["intents"].get(intent)
    if spec is None:
        return [f"unknown intent {intent!r}"]
    if action.get("domain") != schema["domain"]:
        return [f"domain {action.get('domain')!r} is not {schema['domain']!r}"]

    problems = []
    entities = action.get("entities") or {}
    for key in spec["required"]:
        if not entities.get(key):
            problems.append(f"missing required entity {key!r}")
    for key, value in entities.items():
        allowed = spec["entities"].get(key)
        if allowed is None:
            problems.append(f"unknown entity {key!r} for intent {intent!r}")
        elif "enum" in allowed and value not in allowed["enum"]:
            problems.append(f"{key}={value!r} not in {allowed['enum']}")
        elif not isinstance(value, str) or not value:
            problems.append(f"{key} must be a non-empty string")
    return problems


def main():
    schema = load_schema("messaging")
    rows = json.loads(RAW.read_text(encoding="utf-8"))

    good, bad = [], []
    for row in rows:
        prompt = row.get("prompt") or ""
        if not prompt.strip():
            bad.append((prompt, ["empty prompt"]))
            continue
        action = row.get("response")
        problems = validate_action(schema, action)
        if problems:
            bad.append((prompt, problems))
            continue
        # Training format: always a list of actions, even when there is only one.
        good.append({"prompt": prompt, "response": {"actions": [action]}})

    out = ROOT / "data" / "messaging.jsonl"
    out.write_text(
        "".join(json.dumps(r, ensure_ascii=False) + "\n" for r in good),
        encoding="utf-8",
    )

    print(f"{len(good)} rows written to {out.relative_to(ROOT)}")
    for prompt, problems in bad:
        print(f"REJECTED {prompt!r}: {'; '.join(problems)}")


if __name__ == "__main__":
    main()
