"""Secret Santa matcher: reads the Google Form CSV, makes random
matches, and emails each person their giftee's answers.
Pairings are never printed or saved, so nobody (not even the
organizer) knows who has who."""

import argparse
import csv
import getpass
import random
import re
import smtplib
from email.headerregistry import Address
from email.message import EmailMessage

NAME_COL = "Your name"
EMAIL_COL = "Email"
HIDDEN_COLS = {"Timestamp", NAME_COL, EMAIL_COL}

# How each Form question reads in the email. Questions not listed
# here just show their original wording.
LABELS = {
    "Favorite color": "Their favorite color",
    "Favorite candy or snack": "Candy or snacks they love",
    "Favorite drink": "Drinks they love",
    "Favorite scent": "Scents they love",
    "Favorite places to shop": "Places they love to shop",
    "Favorite restaurants": "Restaurants they love",
    "Hobbies or interests": "Their hobbies and interests",
    "Favorite music or artists": "Music they love",
    "Favorite sports team": "The team they root for",
    "Favorite TV shows or movies": "Shows and movies they love",
    "Favorite books or authors": "Books and authors they love",
    "Wild card (anything!)": "A little something extra",
    "Would you like any of these?": "They would love any of these gifts",
    "Any allergies or sensitivities?": "Allergies or sensitivities",
    "Clothing and shoe size": "Their sizes",
    "Anything you don't want or need?": "Please skip",
    "Wishlist item #1": "Wish list #1",
    "Wishlist item #2": "Wish list #2",
    "Wishlist item #3": "Wish list #3",
}


def load_people(csv_path):
    """Read form responses, trimming stray spaces in headers and answers."""
    with open(csv_path, newline="", encoding="utf-8-sig") as f:
        people = [
            {k.strip(): (v or "").strip() for k, v in row.items()}
            for row in csv.DictReader(f)
        ]
    missing = [c for c in (NAME_COL, EMAIL_COL) if people and c not in people[0]]
    if missing:
        raise SystemExit(
            f"The CSV has no {' or '.join(repr(c) for c in missing)} column. "
            "Update NAME_COL / EMAIL_COL at the top of the script to match your Form's headers."
        )
    if len(people) < 2:
        raise SystemExit("Need at least 2 people for a Secret Santa!")
    names = [p[NAME_COL].lower() for p in people]
    if len(set(names)) != len(names):
        raise SystemExit("Someone's in here twice. Delete the extra row and rerun.")
    bad = [p[NAME_COL] or "(blank name)" for p in people
           if not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", p[EMAIL_COL])]
    if bad:
        raise SystemExit(f"Missing or invalid email for: {', '.join(bad)}. Fix the CSV and rerun.")
    return people


def load_avoid_pairs(avoid_path, people):
    """Read pairs that shouldn't gift each other, one 'Name, Name'
    per line. Works both ways."""
    known = {p[NAME_COL].lower() for p in people}
    pairs = set()
    with open(avoid_path, encoding="utf-8") as f:
        for line_num, line in enumerate(f, start=1):
            if not line.strip():
                continue
            names = [n.strip().lower() for n in line.split(",")]
            if len(names) != 2:
                raise SystemExit(
                    f"Line {line_num} of the avoid file needs exactly two names."
                )
            unknown = [n for n in names if n not in known]
            if unknown:
                raise SystemExit(
                    f"Line {line_num}: {', '.join(unknown)} "
                    "isn't in the CSV. Check the spelling."
                )
            pairs.add(frozenset(names))
    return pairs


# Email wording used when no --settings file is given (or a key is left out).
DEFAULT_SETTINGS = {
    "budget": "$50",
    "event": "our Christmas celebration on Christmas Eve",
    "from_name": "Santa's Head Elf",
    "signature": "Be merry,\nSanta's Head Elf",
}


def load_settings(settings_path):
    """Read 'key: value' lines for the email wording. A \\n in a
    value becomes a line break (for multi-line signatures)."""
    settings = dict(DEFAULT_SETTINGS)
    with open(settings_path, encoding="utf-8") as f:
        for line_num, line in enumerate(f, start=1):
            line = line.strip()
            if not line or line.startswith("#"):
                continue
            if ":" not in line:
                raise SystemExit(
                    f"Line {line_num} of the settings file needs a 'key: value' format."
                )
            key, value = (part.strip() for part in line.split(":", 1))
            key = key.lower()
            if key not in DEFAULT_SETTINGS:
                raise SystemExit(
                    f"Line {line_num}: '{key}' isn't a setting. "
                    f"Use one of: {', '.join(DEFAULT_SETTINGS)}."
                )
            settings[key] = "\n".join(part.strip() for part in value.split("\\n"))
    empty = [k for k, v in settings.items() if not v.strip()]
    if empty:
        raise SystemExit(f"The settings file has no value for: {', '.join(empty)}.")
    return settings


MAX_TRIES = 1000


def make_matches(people, avoid=frozenset()):
    """Shuffle everyone into one big gift loop where each person
    gifts the next one. Reshuffles until no avoided pair matches."""
    order = people[:]
    for attempt in range(1, MAX_TRIES + 1):
        random.shuffle(order)
        matches = [(order[i], order[(i + 1) % len(order)]) for i in range(len(order))]
        if not any(
            frozenset((g[NAME_COL].lower(), r[NAME_COL].lower())) in avoid
            for g, r in matches
        ):
            print(f"🎁 Matches locked in on roll #{attempt}!")
            return matches
        print(f"🎲 Roll #{attempt} put an avoided pair together. Re-rolling...")
    raise SystemExit("Couldn't find matches that avoid every pair. Try removing one.")


def format_answers(giftee):
    """Turn the giftee's answers into friendly text, skipping blanks."""
    lines = []
    for question, answer in giftee.items():
        if question in HIDDEN_COLS or not answer:
            continue
        label = LABELS.get(question, question)
        lines.append(f"{label}:\n  {answer.replace(';', ', ')}")
    return "\n\n".join(lines)


def build_email(giver, giftee, sender, settings=DEFAULT_SETTINGS):
    """Create the match email for one Secret Santa."""
    msg = EmailMessage()
    msg["From"] = Address(settings["from_name"], addr_spec=sender)
    msg["To"] = giver[EMAIL_COL]
    msg["Subject"] = "🎅🏽 Your Secret Santa match is here!"
    msg.set_content(
        f"Ho ho ho, {giver[NAME_COL]}! 🎄\n\n"
        f"You're the Secret Santa for... {giftee[NAME_COL]}! 🎁\n\n"
        "Here's what they shared to help you shop:\n\n"
        f"{format_answers(giftee)}\n\n"
        f"Remember: {settings['budget']} limit, and keep it a secret! 🤫\n"
        f"See you at {settings['event']}!\n\n"
        f"{settings['signature']}"
    )
    return msg


def main():
    parser = argparse.ArgumentParser(description="Send Secret Santa matches.")
    parser.add_argument("csv_path", help="Path to the Form responses CSV")
    parser.add_argument(
        "--sender", required=True, help="Gmail address the match emails come from"
    )
    parser.add_argument("--avoid", help="Text file of 'Name, Name' pairs to keep apart")
    parser.add_argument(
        "--settings", help="Text file of 'key: value' lines for the email wording"
    )
    args = parser.parse_args()

    settings = load_settings(args.settings) if args.settings else DEFAULT_SETTINGS
    people = load_people(args.csv_path)
    avoid = load_avoid_pairs(args.avoid, people) if args.avoid else set()
    emails = [
        build_email(giver, giftee, args.sender, settings)
        for giver, giftee in make_matches(people, avoid)
    ]
    random.shuffle(emails)  # send in random order so the console can't reveal the gift loop
    password = getpass.getpass(f"App password for {args.sender}: ").replace(" ", "")

    with smtplib.SMTP_SSL("smtp.gmail.com", 465) as server:
        try:
            server.login(args.sender, password)
        except (smtplib.SMTPAuthenticationError, smtplib.SMTPServerDisconnected):
            raise SystemExit(
                "Gmail didn't accept the login. Double-check "
                "the App Password. Nothing was sent. 🎄"
            )
        for msg in emails:
            server.send_message(msg)
            print(f"Sent to {msg['To']} ✅")


if __name__ == "__main__":
    main()
