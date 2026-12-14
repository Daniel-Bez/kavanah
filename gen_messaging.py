"""Generate synthetic messaging examples from templates. Deterministic: same seed, same file."""
import json
import random
from itertools import product
from pathlib import Path

from import_examples import load_schema, validate_action
from messages import NEUTRAL_MESSAGES, REWRITE_MESSAGES

SEED = 42
COUNT = 200

#verbs grouped by template family
SEND_VERBS = ["תשלח", "שלח", "תשלחי", "שלחי", "תכתוב", "תכתבי"]
SAY_VERBS = ["תגיד", "תגידי"]
#name as spoken, kind decides how a message addressed to them is built, unisex names default to male.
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

SEND_TEMPLATES = [
    "{verb} {phrase} הודעה {to_name} ש{message}",
    "{verb} {to_name} {phrase} ש{message}",
    "{verb} {phrase} {to_name} ש{message}",
]

#opening clause: app named first, then the command
OPEN_APPS = [("הוואצאפ", "whatsapp"), ("הטלגרם", "telegram")]
OPEN_VERBS = [("תפתח", "תשלח"), ("תפתחי", "תשלחי")]

#relative frequency per transport
TRANSPORT_WEIGHTS = {None: 3, "whatsapp": 2, "telegram": 2, "instagram": 1, "tiktok": 1, "sms": 1}

EVAL_PATH = Path(__file__).parent / "data" / "messaging.jsonl"
OUT = Path(__file__).parent / "data" / "messaging_generated.jsonl"


def to_name(name):
    """Prefix ל for 'to', dropping the ה of a definite noun: הצוות -> לצוות, אמא -> לאמא."""
    return "ל" + name[1:] if name.startswith("ה") else "ל" + name


def message_pairs(kind):
    """(spoken, sent) pairs for one recipient kind."""
    pairs = list(NEUTRAL_MESSAGES)
    for entry in REWRITE_MESSAGES:
        spoken_variants, sent = entry[kind]
        pairs += [(spoken, sent) for spoken in spoken_variants]
    return pairs


def eval_strings():
    """Every sentence and message text already used by the real eval set."""
    prompts, texts = [], []
    for line in EVAL_PATH.read_text(encoding="utf-8").splitlines():
        row = json.loads(line)
        prompts.append(row["prompt"])
        for action in row["response"]["actions"]:
            texts += [v for v in action["entities"].values() if isinstance(v, str)]
    return prompts, texts


def make_action(name, transport, message):
    entities = {"person": name}
    if transport:
        entities["transport_name"] = transport
    entities["message_text"] = message
    return {"domain": "messaging", "intent": "send_message", "entities": entities}


def all_rows():
    """Yield every unique (prompt, action) pair from the templates."""
    seen = set()
    eval_prompts, eval_texts = eval_strings()

    def emit(prompt, action):
        prompt = " ".join(prompt.split())  # collapse double spaces from empty slots
        if prompt not in seen:
            seen.add(prompt)
            return prompt, action
        return None

    def leaks(spoken, sent):
        return sent in eval_texts or any(s in p for p in eval_prompts for s in (spoken, sent))

    for template, verbs, side in [
        *[(t, SEND_VERBS, "spoken") for t in SEND_TEMPLATES],
        ("{verb} {to_name} ש{message}", SAY_VERBS, "spoken"),
        ("{verb} {to_name} {phrase} ש{message}", SAY_VERBS, "spoken"),
        ("{verb} {to_name}: {message}", SAY_VERBS, "sent"),
    ]:
        # Only vary the transport when the template actually shows it in the sentence.
        slots = TRANSPORTS if "{phrase}" in template else [("", None)]
        for verb, (name, kind), (phrase, transport) in product(verbs, NAMES, slots):
            for spoken, sent in message_pairs(kind):
                if leaks(spoken, sent):
                    continue
                message = spoken if side == "spoken" else sent
                row = emit(
                    template.format(verb=verb, phrase=phrase, to_name=to_name(name), message=message),
                    make_action(name, transport, sent),
                )
                if row:
                    yield row

    for (app, transport), (open_verb, send_verb), (name, kind) in product(OPEN_APPS, OPEN_VERBS, NAMES):
        for spoken, sent in message_pairs(kind):
            if leaks(spoken, sent):
                continue
            row = emit(
                f"{open_verb} את {app} ו{send_verb} הודעה {to_name(name)} ש{spoken}",
                make_action(name, transport, sent),
            )
            if row:
                yield row


def sample_by_weights(rows, count, weights, rng):
    """Pick rows so each transport bucket's share follows the weights."""
    buckets = {}
    for row in rows:
        buckets.setdefault(row[1]["entities"].get("transport_name"), []).append(row)
    for bucket in buckets.values():
        rng.shuffle(bucket)

    total = sum(weights.get(k, 1) for k in buckets)
    picked = []
    for k, bucket in buckets.items():
        n = min(int(count * weights.get(k, 1) / total), len(bucket))
        picked += bucket[:n]
        del bucket[:n]

    rest = [r for bucket in buckets.values() for r in bucket]
    rng.shuffle(rest)
    picked += rest[: count - len(picked)]
    rng.shuffle(picked)
    return picked[:count]


def main():
    rng = random.Random(SEED)
    schema = load_schema("messaging")

    rows = list(all_rows())
    if COUNT > len(rows):
        raise SystemExit(f"COUNT={COUNT} but only {len(rows)} unique combinations exist")

    sampled = sample_by_weights(rows, COUNT, TRANSPORT_WEIGHTS, rng)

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
