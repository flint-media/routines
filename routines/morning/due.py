"""Print the routines due today, one "<slug> <model> [<effort>]" line each.

A routine is routines/morning/<slug>/PROMPT.md, whose front matter reads

    ---
    when: chaque jour | <days of the week, French: "lundi et jeudi", "lundi, jeudi">
    model: opus | sonnet | haiku | fable
    effort: low | medium | high | xhigh | max     (optional)
    ---

and routines/morning/<slug>/last_run, the UTC timestamp of its last completed run, written only by
--done <slug>. A routine is due when one of its days falls after the day of its last_run and up to
today, in Paris: a missed day is caught up the next one. No last_run means due now. A malformed
front matter or last_run stops the script.

--routines prints the documents of the Routines page's `routines` collection, one JSON line each:
{"id", "title", "when", "order"}, the title being the prompt's first heading.
"""

import argparse
import json
import re
import sys
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

PARIS = ZoneInfo("Europe/Paris")
DAYS = {"lundi": 0, "mardi": 1, "mercredi": 2, "jeudi": 3, "vendredi": 4, "samedi": 5, "dimanche": 6}
MODELS = {"opus", "sonnet", "haiku", "fable"}
EFFORTS = {"low", "medium", "high", "xhigh", "max"}


def front_matter(path):
    lines = path.read_text().splitlines()
    if not lines or lines[0] != "---":
        raise ValueError(f"{path}: no front matter")
    fields = {}
    for line in lines[1:]:
        if line == "---":
            return fields
        key, sep, value = line.partition(":")
        if not sep:
            raise ValueError(f"{path}: bad front matter line {line!r}")
        fields[key.strip()] = value.strip()
    raise ValueError(f"{path}: front matter never closed")


def weekdays(when, path):
    if when == "chaque jour":
        return set(DAYS.values())
    days = set()
    for word in re.split(r",| et ", when):
        word = word.strip()
        if word not in DAYS:
            raise ValueError(f"{path}: unknown day {word!r} in when")
        days.add(DAYS[word])
    return days


STAMP = "%Y-%m-%dT%H:%M:%SZ"


def last_run(path):
    if not path.exists():
        return None
    text = path.read_text()
    try:
        stamp = datetime.strptime(text, STAMP + "\n")
    except ValueError:
        raise ValueError(f"{path}: must hold one UTC timestamp line, got {text!r}") from None
    return stamp.replace(tzinfo=timezone.utc).astimezone(PARIS).date()


def done(root, slug, now):
    folder = root / slug
    if not (folder / "PROMPT.md").exists():
        raise ValueError(f"no routine {slug!r}")
    path = folder / "last_run"
    partial = folder / "last_run.partial"
    partial.write_text(now.strftime(STAMP) + "\n")
    partial.replace(path)
    return path


def routines(root):
    for prompt in sorted(root.glob("*/PROMPT.md")):
        fields = front_matter(prompt)
        missing = {"when", "model"} - {k for k, v in fields.items() if v}
        if missing:
            raise ValueError(f"{prompt}: front matter lacks {', '.join(sorted(missing))}")
        if fields["model"] not in MODELS:
            raise ValueError(f"{prompt}: model must be one of {', '.join(sorted(MODELS))}")
        effort = fields.get("effort")
        if effort is not None and effort not in EFFORTS:
            raise ValueError(f"{prompt}: effort must be one of {', '.join(sorted(EFFORTS))}")
        yield prompt, fields, (prompt.parent.name, fields["model"], effort)


def records(root):
    result = []
    for order, (prompt, fields, routine) in enumerate(routines(root)):
        title = next((line[2:].strip() for line in prompt.read_text().splitlines() if line.startswith("# ")), None)
        if not title:
            raise ValueError(f"{prompt}: no '# ' title")
        result.append({"id": routine[0], "title": title, "when": fields["when"], "order": order})
    return result


def due(root, today):
    result = []
    for prompt, fields, routine in routines(root):
        days = weekdays(fields["when"], prompt)
        last = last_run(prompt.parent / "last_run")
        if last is None:
            result.append(routine)
            continue
        # Rattrapage : un jour prévu manqué depuis le dernier passage rend la routine due.
        start = last + timedelta(days=1)
        span = (today - start).days + 1
        if any((start + timedelta(days=n)).weekday() in days for n in range(span)):
            result.append(routine)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument(
        "--today", type=date.fromisoformat, help="la date à Paris, par défaut aujourd'hui"
    )
    parser.add_argument(
        "--done", metavar="SLUG", help="note que cette routine est allée au bout, maintenant"
    )
    parser.add_argument(
        "--routines", action="store_true", help="les documents de la collection routines de la page"
    )
    args = parser.parse_args()
    root = Path(__file__).resolve().parent
    try:
        if args.done:
            print(done(root, args.done, datetime.now(timezone.utc)).read_text(), end="")
            return
        if args.routines:
            for record in records(root):
                print(json.dumps(record, ensure_ascii=False))
            return
        found = due(root, args.today or datetime.now(PARIS).date())
    except ValueError as error:
        sys.exit(f"due.py: {error}")
    for routine in found:
        print(*(field for field in routine if field))


if __name__ == "__main__":
    main()
