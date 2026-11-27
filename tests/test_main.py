"""Unit tests for the Password Generator service layer (main.py).

Run from the project folder with:

    pip install -r requirements-dev.txt
    pytest

Tests target the service layer only — no routes, no CLI printing.
"""

from __future__ import annotations

import string

import pytest

import main


def test_build_charset_defaults_include_all_types():
    """The default pool has uppercase, lowercase, digits and symbols."""
    pool = main.build_charset()
    assert set(string.ascii_uppercase) <= set(pool)
    assert set(string.ascii_lowercase) <= set(pool)
    assert set(string.digits) <= set(pool)
    assert set(string.punctuation) <= set(pool)


def test_build_charset_single_type():
    """Enabling one type yields exactly that type's characters."""
    assert main.build_charset(False, False, True, False) == string.digits
    assert main.build_charset(False, True, False, False) == string.ascii_lowercase


def test_build_charset_exclude_ambiguous():
    """Ambiguous characters are dropped when requested."""
    pool = main.build_charset(exclude_ambiguous=True)
    assert not (set(pool) & main.AMBIGUOUS)
    assert "a" in pool and "2" in pool


def test_build_charset_empty_pool_raises():
    """Excluding every character type is an error, not an empty pool."""
    with pytest.raises(main.PasswordError, match="Character pool is empty"):
        main.build_charset(False, False, False, False)


def test_generate_password_length_and_pool():
    """A generated password has the requested length and pool characters."""
    pool = main.build_charset(digits=True, uppercase=False,
                              lowercase=False, symbols=False)
    password = main.generate_password(pool, 12)
    assert len(password) == 12
    assert set(password) <= set(pool)


def test_generate_password_length_one():
    """Length 1 is the smallest valid password."""
    assert len(main.generate_password("ab", 1)) == 1


def test_generate_password_length_128():
    """Length 128 is the largest valid password."""
    assert len(main.generate_password("ab", 128)) == 128


def test_generate_password_rejects_bad_length():
    """Lengths outside 1-128 are refused."""
    with pytest.raises(main.PasswordError, match="Length must be between"):
        main.generate_password("ab", 0)
    with pytest.raises(main.PasswordError, match="Length must be between"):
        main.generate_password("ab", 129)
    with pytest.raises(main.PasswordError, match="Length must be between"):
        main.generate_password("ab", -5)


def test_generate_password_rejects_empty_pool():
    """An empty pool is refused with a clear error."""
    with pytest.raises(main.PasswordError, match="Character pool is empty"):
        main.generate_password("", 8)


def test_generate_passwords_count_and_length():
    """generate_passwords returns the requested count at the right length."""
    passwords = main.generate_passwords(length=10, count=5)
    assert len(passwords) == 5
    assert all(len(pw) == 10 for pw in passwords)


def test_generate_passwords_defaults():
    """Defaults are one 16-character password."""
    passwords = main.generate_passwords()
    assert len(passwords) == 1
    assert len(passwords[0]) == 16


def test_generate_passwords_digits_only():
    """Digits-only passwords contain digits and nothing else."""
    passwords = main.generate_passwords(
        length=6, count=3, uppercase=False, lowercase=False,
        symbols=False)
    assert all(set(pw) <= set(string.digits) for pw in passwords)


def test_generate_passwords_rejects_bad_count():
    """Counts outside 1-20 are refused."""
    with pytest.raises(main.PasswordError, match="Count must be between"):
        main.generate_passwords(count=0)
    with pytest.raises(main.PasswordError, match="Count must be between"):
        main.generate_passwords(count=21)


def test_generate_passwords_rejects_bad_length():
    """Lengths outside 1-128 are refused by generate_passwords too."""
    with pytest.raises(main.PasswordError, match="Length must be between"):
        main.generate_passwords(length=0)
    with pytest.raises(main.PasswordError, match="Length must be between"):
        main.generate_passwords(length=200)


def test_generate_passwords_rejects_empty_pool():
    """Excluding every type is refused by generate_passwords too."""
    with pytest.raises(main.PasswordError, match="Character pool is empty"):
        main.generate_passwords(uppercase=False, lowercase=False,
                                digits=False, symbols=False)


def test_character_type_count():
    """The type count reflects exactly which types are enabled."""
    assert main.character_type_count(True, True, True, True) == 4
    assert main.character_type_count(False, True, False, False) == 1
    assert main.character_type_count(False, False, False, False) == 0


def test_cmd_generate_prints_passwords(capsys):
    """The CLI wrapper prints one password per line and returns 0."""
    assert main.cmd_generate(main.build_parser().parse_args(
        ["--length", "8", "--count", "2"])) == 0
    lines = capsys.readouterr().out.splitlines()
    assert len(lines) == 2
    assert all(len(line) == 8 for line in lines)


def test_cmd_generate_bad_input_returns_1(capsys):
    """The CLI wrapper prints the error to stderr and returns 1."""
    args = main.build_parser().parse_args(["--length", "0"])
    assert main.cmd_generate(args) == 1
    captured = capsys.readouterr()
    assert "Length must be between" in captured.err
    assert captured.out == ""
