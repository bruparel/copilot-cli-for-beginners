"""Comprehensive tests for get_book_details in utils.py."""

import pytest

from utils import get_book_details


@pytest.fixture
def valid_inputs():
    """Provide standard valid book details."""
    return ("The Great Gatsby", "F. Scott Fitzgerald", "1925")


class TestGetBookDetails:
    """Tests for get_book_details."""

    # --- Happy path ---

    def test_valid_input(self, monkeypatch, valid_inputs):
        title, author, year = valid_inputs
        inputs = iter([title, author, year])
        monkeypatch.setattr("builtins.input", lambda _: next(inputs))

        result = get_book_details()

        assert result == ("The Great Gatsby", "F. Scott Fitzgerald", 1925)

    def test_valid_input_with_whitespace(self, monkeypatch):
        inputs = iter(["  Dune  ", "  Frank Herbert  ", "  1965  "])
        monkeypatch.setattr("builtins.input", lambda _: next(inputs))

        result = get_book_details()

        assert result == ("Dune", "Frank Herbert", 1965)

    def test_year_zero(self, monkeypatch, capsys):
        inputs = iter(["Ancient Text", "Unknown", "0"])
        monkeypatch.setattr("builtins.input", lambda _: next(inputs))

        result = get_book_details()

        assert result is None
        assert "Invalid year" in capsys.readouterr().out

    def test_negative_year(self, monkeypatch, capsys):
        inputs = iter(["The Republic", "Plato", "-380"])
        monkeypatch.setattr("builtins.input", lambda _: next(inputs))

        result = get_book_details()

        assert result is None
        assert "Invalid year" in capsys.readouterr().out

    # --- Empty strings ---

    def test_empty_title_returns_none(self, monkeypatch, capsys):
        inputs = iter(["", "Author", "2000"])
        monkeypatch.setattr("builtins.input", lambda _: next(inputs))

        result = get_book_details()

        assert result is None
        assert "Title cannot be empty" in capsys.readouterr().out

    def test_whitespace_only_title_returns_none(self, monkeypatch, capsys):
        inputs = iter(["   ", "Author", "2000"])
        monkeypatch.setattr("builtins.input", lambda _: next(inputs))

        result = get_book_details()

        assert result is None
        assert "Title cannot be empty" in capsys.readouterr().out

    def test_empty_author_returns_none(self, monkeypatch, capsys):
        inputs = iter(["Valid Title", "", "2000"])
        monkeypatch.setattr("builtins.input", lambda _: next(inputs))

        result = get_book_details()

        assert result is None
        assert "Author cannot be empty" in capsys.readouterr().out

    def test_whitespace_only_author_returns_none(self, monkeypatch, capsys):
        inputs = iter(["Valid Title", "   ", "2000"])
        monkeypatch.setattr("builtins.input", lambda _: next(inputs))

        result = get_book_details()

        assert result is None
        assert "Author cannot be empty" in capsys.readouterr().out

    # --- Invalid year formats ---

    @pytest.mark.parametrize("invalid_year", [
        "abc",
        "twenty",
        "19.95",
        "2000AD",
        "",
        "!@#$",
        "12 34",
    ])
    def test_invalid_year_returns_none(self, monkeypatch, capsys, invalid_year):
        inputs = iter(["Some Book", "Some Author", invalid_year])
        monkeypatch.setattr("builtins.input", lambda _: next(inputs))

        result = get_book_details()

        assert result is None
        assert "Invalid year" in capsys.readouterr().out

    def test_year_below_min_returns_none(self, monkeypatch, capsys):
        inputs = iter(["Old Book", "Author", "1449"])
        monkeypatch.setattr("builtins.input", lambda _: next(inputs))

        result = get_book_details()

        assert result is None
        assert "Invalid year" in capsys.readouterr().out

    def test_year_above_max_returns_none(self, monkeypatch, capsys):
        inputs = iter(["Future Book", "Author", "9999"])
        monkeypatch.setattr("builtins.input", lambda _: next(inputs))

        result = get_book_details()

        assert result is None
        assert "Invalid year" in capsys.readouterr().out

    def test_year_at_min_boundary(self, monkeypatch):
        inputs = iter(["Gutenberg Book", "Author", "1450"])
        monkeypatch.setattr("builtins.input", lambda _: next(inputs))

        result = get_book_details()

        assert result == ("Gutenberg Book", "Author", 1450)

    def test_year_at_max_boundary(self, monkeypatch):
        from datetime import datetime
        current_year = str(datetime.now().year)
        inputs = iter(["New Book", "Author", current_year])
        monkeypatch.setattr("builtins.input", lambda _: next(inputs))

        result = get_book_details()

        assert result == ("New Book", "Author", int(current_year))

    # --- Very long titles ---

    def test_very_long_title(self, monkeypatch):
        long_title = "A" * 10_000
        inputs = iter([long_title, "Author", "2020"])
        monkeypatch.setattr("builtins.input", lambda _: next(inputs))

        result = get_book_details()

        assert result is not None
        assert result[0] == long_title
        assert len(result[0]) == 10_000

    def test_very_long_author(self, monkeypatch):
        long_author = "B" * 10_000
        inputs = iter(["Title", long_author, "2020"])
        monkeypatch.setattr("builtins.input", lambda _: next(inputs))

        result = get_book_details()

        assert result is not None
        assert result[1] == long_author

    # --- Special characters in author names ---

    @pytest.mark.parametrize("author", [
        "José Saramago",
        "Ngũgĩ wa Thiong'o",
        "Стругацкие",
        "村上春樹",
        "Gabriel García Márquez",
        "Урсула Ле Гуин",
        "J.R.R. Tolkien",
        "Anne-Marie O'Brien",
        'Author "Nickname" Last',
        "Author\\Backslash",
    ])
    def test_special_characters_in_author(self, monkeypatch, author):
        inputs = iter(["A Book", author, "2000"])
        monkeypatch.setattr("builtins.input", lambda _: next(inputs))

        result = get_book_details()

        assert result is not None
        assert result[1] == author

    def test_special_characters_in_title(self, monkeypatch):
        title = "Héllo: A «Story» of Ñ & ½ — 日本語"
        inputs = iter([title, "Author", "2020"])
        monkeypatch.setattr("builtins.input", lambda _: next(inputs))

        result = get_book_details()

        assert result is not None
        assert result[0] == title
