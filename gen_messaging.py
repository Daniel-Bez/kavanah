"""Generate synthetic messaging examples from templates. Deterministic: same seed, same file."""
import json
import random
from itertools import product
from pathlib import Path

from import_examples import load_schema, validate_action

SEED = 42
COUNT = 200

#verbs grouped by template family
SEND_VERBS = ["תשלח", "שלח", "תשלחי", "תכתוב"]
SAY_VERBS = ["תגיד", "תגידי"]
#name as spoken, kind kind decides how a message addressed to them is built, unisex names default to male.
NAMES = [("דני", "male"), ("נועה", "female"), ("אמא", "female"), ("שחר", "male"), ("הצוות", "plural"), ("החברים", "plural")]

TRANSPORTS = [
    ("", None),
    ("בוואטסאפ", "whatsapp"),
    ("בוואצאפ", "whatsapp"),
    ("בווצאפ", "whatsapp"),
    ("בטלגרם", "telegram"),
    ("באינסטגרם", "instagram"),
    ("בטיקטוק", "tiktok"),
    ("בסמס", "sms"),
]
#messages are quoted from the speaker are safe for any recipient
# numbers are copied exactly, digits stay digits, words stay words
# secondperson messages need a gendered rewrite
MESSAGES = ["אני מאחר", "אני מאחרת", "אני בדרך", "אני מגיע ב-10", "אני מגיעה בעשר וחצי"]

SEND_TEMPLATES = [
    "{verb} {phrase} הודעה {to_name} ש{message}",
    "{verb} {to_name} {phrase} ש{message}",
]
SAY_TEMPLATES = [
    "{verb} {to_name} ש{message}",
    "{verb} {to_name} {phrase} ש{message}",
]

OPEN_APPS = [("הוואצאפ", "whatsapp"), ("הטלגרם", "telegram")]

OUT = Path(__file__).parent / "data" / "messaging_generated.jsonl"


def to_name(name):
    """Prefix ל for 'to', dropping the ה of a definite noun: הצוות -> לצוות, אמא -> לאמא."""
    return "ל" + name[1:] if name.startswith("ה") else "ל" + name


def make_action(name, transport, message):
    entities = {"person": name}
    if transport:
        entities["transport_name"] = transport
    entities["message_text"] = message
    return {"domain": "messaging", "intent": "send_message", "entities": entities}


def all_rows():
    """Yield every unique (prompt, action) pair from the templates."""
    seen = set()

    def emit(prompt, action):
        prompt = " ".join(prompt.split())  # collapse double spaces from empty slots
        if prompt not in seen:
            seen.add(prompt)
            return prompt, action
        return None

    for template, verbs in [(SEND_TEMPLATES, SEND_VERBS), (SAY_TEMPLATES, SAY_VERBS)]:
        for t in template:
            for verb, (name, _kind), (phrase, transport) in product(verbs, NAMES, TRANSPORTS):
                for message in MESSAGES:
                    row = emit(
                        t.format(verb=verb, phrase=phrase, to_name=to_name(name), message=message),
                        make_action(name, transport, message),
                    )
                    if row:
                        yield row

    for (app, transport), verb, (name, _kind) in product(OPEN_APPS, SEND_VERBS, NAMES):
        for message in MESSAGES:
            row = emit(
                f"תפתח את {app} ו{verb} הודעה {to_name(name)} ש{message}",
                make_action(name, transport, message),
            )
            if row:
                yield row


def main():
    rng = random.Random(SEED)
    schema = load_schema("messaging")

    rows = list(all_rows())
    if COUNT > len(rows):
        raise SystemExit(f"COUNT={COUNT} but only {len(rows)} unique combinations exist")

    sampled = rng.sample(rows, COUNT)

    problems = []
    for prompt, action in sampled:
        for problem in validate_action(schema, action):
            problems.append(f"{prompt!r}: {problem}")
    if problems:
        raise SystemExit("generator produced invalid rows:\n" + "\n".join(problems))

    OUT.write_text(
        "".join(
            json.dumps({"prompt": p, "response": {"actions": [a]}}, ensure_ascii=False) + "\n"
            for p, a in sampled
        ),
        encoding="utf-8",
    )
    print(f"{len(sampled)} rows written to {OUT.name} ({len(rows)} combinations available)")


if __name__ == "__main__":
    main()
