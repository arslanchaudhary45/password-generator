#!/usr/bin/env python3
"""Generate secure random passwords.

Architecture
------------
This module is the **service layer**: pure functions that own the
password rules and validation (``build_charset``,
``generate_password`` and ``generate_passwords``). They raise
:class:`PasswordError` on bad input instead of printing or exiting,
so the command-line app and the Flask web app (``app.py``) can both
use them.

The ``cmd_generate`` function at the bottom is the thin command-line
wrapper: it turns parsed arguments into a service call and prints the
results. ``app.py`` does the same for HTTP requests.

Usage:
    python main.py                          # one 16-char password
    python main.py --length 24 --count 5    # five 24-char passwords
    python main.py --no-symbols --exclude-ambiguous
    python main.py --no-uppercase --no-digits --length 10
"""

from __future__ import annotations

import argparse
import secrets
import string
import sys

# Characters that are easily confused with each other.
AMBIGUOUS = set("l1I|O0")

MIN_LENGTH = 1
MAX_LENGTH = 128
MIN_COUNT = 1
MAX_COUNT = 20


class PasswordError(ValueError):
    """Raised when a password request is invalid (bad size, empty pool)."""


# ---------------------------------------------------------------------------
# Service layer (pure functions; no printing, no exiting)
# ---------------------------------------------------------------------------

def build_charset(uppercase: bool = True, lowercase: bool = True,
                  digits: bool = True, symbols: bool = True,
                  exclude_ambiguous: bool = False) -> str:
    """Assemble the allowed character pool from the character options.

    Raises :class:`PasswordError` when every character type is
    excluded, leaving an empty pool.
    """
    pool = ""
    if uppercase:
        pool += string.ascii_uppercase
    if lowercase:
        pool += string.ascii_lowercase
    if digits:
        pool += string.digits
    if symbols:
        pool += string.punctuation
    if exclude_ambiguous:
        pool = "".join(ch for ch in pool if ch not in AMBIGUOUS)
    if not pool:
        raise PasswordError(
            "Character pool is empty: you excluded every character type. "
            "Re-enable at least one of uppercase, lowercase, digits or symbols."
        )
    return pool


def character_type_count(uppercase: bool = True, lowercase: bool = True,
                         digits: bool = True, symbols: bool = True) -> int:
    """Return how many of the four character types are enabled."""
    return sum((bool(uppercase), bool(lowercase), bool(digits),
                bool(symbols)))


def generate_password(pool: str, length: int) -> str:
    """Generate one password from ``pool`` using a CSPRNG.

    Raises :class:`PasswordError` when the pool is empty or the
    length is outside 1-128.
    """
    if not pool:
        raise PasswordError(
            "Character pool is empty: you excluded every character type. "
            "Re-enable at least one of uppercase, lowercase, digits or symbols."
        )
    if length < MIN_LENGTH or length > MAX_LENGTH:
        raise PasswordError(
            f"Length must be between {MIN_LENGTH} and {MAX_LENGTH}.")
    return "".join(secrets.choice(pool) for _ in range(length))


def generate_passwords(length: int = 16, count: int = 1,
                       uppercase: bool = True, lowercase: bool = True,
                       digits: bool = True, symbols: bool = True,
                       exclude_ambiguous: bool = False) -> list[str]:
    """Generate ``count`` passwords of ``length`` characters.

    Raises :class:`PasswordError` when the length is outside 1-128,
    the count is outside 1-20, or the character pool is empty.
    """
    if length < MIN_LENGTH or length > MAX_LENGTH:
        raise PasswordError(
            f"Length must be between {MIN_LENGTH} and {MAX_LENGTH}.")
    if count < MIN_COUNT or count > MAX_COUNT:
        raise PasswordError(
            f"Count must be between {MIN_COUNT} and {MAX_COUNT}.")
    pool = build_charset(uppercase, lowercase, digits, symbols,
                         exclude_ambiguous)
    return [generate_password(pool, length) for _ in range(count)]


# ---------------------------------------------------------------------------
# Command-line wrapper (thin: arguments -> service -> printed output)
# ---------------------------------------------------------------------------

def cmd_generate(args: argparse.Namespace) -> int:
    """Generate passwords from parsed CLI arguments."""
    try:
        passwords = generate_passwords(
            args.length, args.count,
            uppercase=not args.no_uppercase,
            lowercase=not args.no_lowercase,
            digits=not args.no_digits,
            symbols=not args.no_symbols,
            exclude_ambiguous=args.exclude_ambiguous)
    except PasswordError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1
    for password in passwords:
        print(password)
    return 0


def build_parser() -> argparse.ArgumentParser:
    """Build the command-line argument parser."""
    parser = argparse.ArgumentParser(
        description="Generate secure random passwords."
    )
    parser.add_argument(
        "--length", type=int, default=16,
        help="Password length (default: 16)",
    )
    parser.add_argument(
        "--no-uppercase", action="store_true",
        help="Exclude uppercase letters",
    )
    parser.add_argument(
        "--no-lowercase", action="store_true",
        help="Exclude lowercase letters",
    )
    parser.add_argument(
        "--no-digits", action="store_true",
        help="Exclude digits",
    )
    parser.add_argument(
        "--no-symbols", action="store_true",
        help="Exclude symbols/punctuation",
    )
    parser.add_argument(
        "--count", type=int, default=1,
        help="How many passwords to generate (default: 1)",
    )
    parser.add_argument(
        "--exclude-ambiguous", action="store_true",
        help="Drop confusing characters (l, 1, I, |, O, 0)",
    )
    parser.set_defaults(func=cmd_generate)
    return parser


def main(argv: list[str] | None = None) -> int:
    """Entry point for the command-line app."""
    parser = build_parser()
    args = parser.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
