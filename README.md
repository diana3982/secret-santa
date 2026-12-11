# 🎅🏽 Secret Santa Matcher

A little Python script that runs a family Secret Santa from start to finish, without the organizer ever knowing who has who.

Everyone fills out a Google Form about their favorite things. The script reads the responses, randomly matches every Secret Santa with a giftee, and emails each person their giftee's name and answers. The pairings are never printed or saved anywhere, so even the person running the script gets to be surprised. 🎁

## ✨ Features

- **Truly anonymous matching.** Pairings only ever exist inside the emails. The console only shows who an email was *sent to*, never who they got.
- **Nobody draws themselves.** Everyone is shuffled into one big gift loop, where each person gifts the next.
- **Pairs to keep apart.** An optional avoid file keeps couples (or anyone else) from drawing each other, in both directions.
- **Friendly emails.** Form questions get rewritten into friendly labels ("Scents they love," "They would love any of these gifts"), and blank answers are skipped.
- **Fails safely.** Every email is built and the Gmail login is checked *before* anything sends, so a typo in a name, a missing or malformed email address, a mistake in the settings file, or a wrong password stops the run with nothing sent.
- **Your own wording.** An optional settings file sets the gift budget, the event, the sender name and the email signature, with no code changes needed.
- **No saved secrets.** The Gmail App Password is typed in when you run the script and is never stored in the code.

## 🧝🏽‍♀️ How it works

1. **Collect answers** with a Google Form, linked to a Google Sheet.
2. **Export** the Sheet as a CSV (File → Download → Comma-separated values).
3. **Run the script.** It:
   - reads and cleans up the CSV
   - checks for duplicate entries
   - shuffles everyone into a gift loop, re-rolling until no avoided pair is matched
   - logs in to Gmail and emails each Secret Santa their match

## 📸 Screenshots

Here's what a Secret Santa match email looks like (from a test run with our reindeer, of course):

![A Secret Santa match email from Elfie](docs/Rudolph_email.png)

<details>
<summary>See the rest of the test run's emails 🦌</summary>

![Comet's match email](docs/Comet_email.png)
![Elfie's match email](docs/Elfie_email.png)
![Mrs. Claus's match email](docs/mrs_clause_email.png)
![Santa's match email](docs/santa_email.png)

</details>

## 🛠️ Setup

You'll need Python 3 and a Gmail account to send from. (A fun dedicated one is recommended. Ours is Elfie, Santa's Head Elf.)

1. On the sending Gmail account, turn on **2-Step Verification**.
2. Create an **App Password** at [myaccount.google.com/apppasswords](https://myaccount.google.com/apppasswords). Google only shows it once, so copy it right away.
3. If your Form uses different wording for the name or email questions, update `NAME_COL` and `EMAIL_COL` to match the CSV headers.

No extra packages are needed. Everything comes from Python's standard library.

## 🎄 Usage

```
python3 secret_santa.py responses.csv --sender your.elf@EXAMPLE.com
```

`--sender` is the Gmail address the match emails come from. Passing it in when you run the script keeps your address out of the code. You'll be asked for that account's App Password next.

To keep certain people from drawing each other:

```
python3 secret_santa.py responses.csv --sender your.elf@EXAMPLE.com --avoid avoid.txt
```

The avoid file has one pair per line, separated by a comma. Each pair works both ways:

```
Santa, Mrs clause
Comet, Rudolph
```

Names have to match what people typed in the Form (capital letters don't matter). If a name isn't found, the script stops and tells you which one, so a typo can never quietly let an avoided pair through.

### ✉️ Email settings

To personalize the email, pass a settings file:

```
python3 secret_santa.py responses.csv --sender your.elf@EXAMPLE.com --settings email_settings.txt
```

Each line is a `key: value` pair. Lines starting with `#` are ignored, and `\n` starts a new line, so a signature can span several lines:

```
# Email wording for the match emails. Lines starting with # are ignored.
# Any setting you leave out uses the script's default.
# Use \n for a line break (handy for a multi-line signature).

budget: $50
event: at the North Pole holiday party on December 24th
from_name: Elfie, Santa's Head Elf
signature: Be merry,\nElfie 🧝🏽‍♀️
```

> [!NOTE]
> Every setting has to fit on one line of the file. Any line break you want in the email must be written as `\n` (for example, `Be merry,\nElfie`). Pressing Enter in the middle of a setting splits it into a second line that the script can't read, so the run stops with an error.

| Setting | Where it shows up | Default |
| --- | --- | --- |
| `budget` | "Remember: **$50** limit, and keep it a secret!" | `$50` |
| `event` | "See you **at our Christmas celebration on Christmas Eve**!" (or just `on 12/25`) | `at our Christmas celebration on Christmas Eve` |
| `from_name` | The sender name people see in their inbox | `Santa's Head Elf` |
| `signature` | The sign-off at the bottom of the email | `Be merry,\nSanta's Head Elf` |

Any setting you leave out uses its default, and without `--settings` every default is used. A misspelled setting name stops the run and points to the line.

## 🦌 Try it out

The `examples/` folder has a sample CSV full of reindeer (`EXAMPLE_Secret_Santa_2026.csv`), a sample avoid file (`EXAMPLE_avoid.txt`), and a sample settings file (`EXAMPLE_email_settings.txt`). Every email address in the CSV is fake, so change them to addresses you own before doing a test send.

## 🔒 Privacy

Real form responses and avoid files contain names, emails and personal answers, so `.gitignore` keeps all CSVs, any avoid file, and the local `TEST/` and `real/` folders out of the repo. Only the fake files in `examples/` are committed.

## 📄 License

[MIT](LICENSE) © 2026 Diana Juarez ([diana3982](https://github.com/diana3982))
