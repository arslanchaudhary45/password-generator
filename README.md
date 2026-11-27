# Password Generator

Generate secure random passwords using Python's `secrets` module
(cryptographically strong randomness), with customizable length and
character options.

## Setup

```bash
cd password-generator
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

## Web app

```bash
cd password-generator
pip install -r requirements.txt
python app.py
```

Then open http://127.0.0.1:5000 in your browser. The web app has the same
options as the command line: length, count, character types and excluding
ambiguous characters, with copy buttons and live regeneration. Set the
`PORT` environment variable to run on a different port.

## Tests

```bash
pip install -r requirements-dev.txt
pytest
```

The tests in `tests/` cover the service layer in `main.py`: building the
character pool, generating passwords, length/count limits, the empty-pool
error and the CLI wrapper's exit codes.

## Architecture

- `main.py` — the service layer: character-pool rules, validation and
  password generation (typed functions, `PasswordError` on bad input).
  The `cmd_generate` function at the bottom is a thin command-line
  wrapper around it.
- `app.py` — the Flask web UI: thin routes that validate HTTP input
  and call the service. No password rules live in the routes.
- `templates/` + `static/` — the web pages and the shared design
  system (same layout, colors and components as the other projects).

## Requirements

- Python 3.12+ (standard library only — no third-party packages)

## How to run

```bash
python3 main.py
```

## Options

| Option | Description |
| --- | --- |
| `--length N` | Password length (default: 16) |
| `--no-uppercase` | Exclude uppercase letters (A–Z) |
| `--no-lowercase` | Exclude lowercase letters (a–z) |
| `--no-digits` | Exclude digits (0–9) |
| `--no-symbols` | Exclude symbols/punctuation |
| `--count N` | Generate N passwords at once (default: 1) |
| `--exclude-ambiguous` | Drop confusing characters: `l`, `1`, `I`, `\|`, `O`, `0` |

## Examples

```bash
# One 16-character password (default)
python3 main.py

# Five 24-character passwords
python3 main.py --length 24 --count 5

# Letters and digits only, no confusing characters
python3 main.py --no-symbols --exclude-ambiguous

# Digits only, 6 characters (e.g. a PIN)
python3 main.py --no-uppercase --no-lowercase --no-symbols --length 6
```

Passwords are printed to stdout, one per line.
