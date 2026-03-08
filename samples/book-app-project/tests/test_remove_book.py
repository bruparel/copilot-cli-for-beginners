"""Tests for the improved BookCollection.remove_book() method.

Covers:
- Happy path: removing an existing book
- Case-insensitive title matching
- Book not found returns False
- Removing from an empty collection
- Empty / whitespace title validation
- Collection integrity after removal
- Persistence to disk
"""

import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import pytest
import books
from books import BookCollection


@pytest.fixture(autouse=True)
def use_temp_data_file(tmp_path, monkeypatch):
    """Use a temporary data file for each test."""
    temp_file = tmp_path / "data.json"
    temp_file.write_text("[]")
    monkeypatch.setattr(books, "DATA_FILE", str(temp_file))


@pytest.fixture
def collection():
    """Return a fresh, empty BookCollection."""
    return BookCollection()


@pytest.fixture
def populated_collection(collection):
    """Return a collection pre-loaded with three books."""
    collection.add_book("Dune", "Frank Herbert", 1965)
    collection.add_book("1984", "George Orwell", 1949)
    collection.add_book("Neuromancer", "William Gibson", 1984)
    return collection


class TestRemoveBookHappyPath:
    """Tests for successfully removing an existing book."""

    def test_returns_true_when_book_exists(self, populated_collection):
        result = populated_collection.remove_book("Dune")
        assert result is True

    def test_book_no_longer_in_collection(self, populated_collection):
        populated_collection.remove_book("Dune")
        assert populated_collection.find_book_by_title("Dune") is None

    def test_collection_size_decreases_by_one(self, populated_collection):
        initial_count = len(populated_collection.books)
        populated_collection.remove_book("Dune")
        assert len(populated_collection.books) == initial_count - 1

    def test_other_books_remain_intact(self, populated_collection):
        populated_collection.remove_book("Dune")
        assert populated_collection.find_book_by_title("1984") is not None
        assert populated_collection.find_book_by_title("Neuromancer") is not None

    def test_persists_removal_to_disk(self, populated_collection):
        populated_collection.remove_book("Dune")
        reloaded = BookCollection()
        assert reloaded.find_book_by_title("Dune") is None
        assert len(reloaded.books) == 2


class TestRemoveBookCaseInsensitive:
    """Tests for case-insensitive title matching."""

    @pytest.mark.parametrize("title_variant", [
        "dune",
        "DUNE",
        "Dune",
        "dUnE",
    ])
    def test_case_variants_all_remove(self, populated_collection, title_variant):
        result = populated_collection.remove_book(title_variant)
        assert result is True
        assert populated_collection.find_book_by_title("Dune") is None

    def test_case_insensitive_preserves_other_books(self, populated_collection):
        populated_collection.remove_book("dune")
        assert len(populated_collection.books) == 2


class TestRemoveBookNotFound:
    """Tests for appropriate feedback when a book doesn't exist."""

    def test_returns_false_for_nonexistent_title(self, populated_collection):
        result = populated_collection.remove_book("The Great Gatsby")
        assert result is False

    def test_collection_unchanged_when_not_found(self, populated_collection):
        initial_count = len(populated_collection.books)
        populated_collection.remove_book("Nonexistent Book")
        assert len(populated_collection.books) == initial_count

    def test_partial_title_does_not_match(self, populated_collection):
        result = populated_collection.remove_book("Dun")
        assert result is False
        assert len(populated_collection.books) == 3

    def test_extra_characters_does_not_match(self, populated_collection):
        result = populated_collection.remove_book("Dune 2")
        assert result is False
        assert len(populated_collection.books) == 3

    def test_substring_does_not_match(self, populated_collection):
        result = populated_collection.remove_book("Neuro")
        assert result is False
        assert len(populated_collection.books) == 3

    def test_removing_same_book_twice_returns_false(self, populated_collection):
        populated_collection.remove_book("Dune")
        result = populated_collection.remove_book("Dune")
        assert result is False


class TestRemoveBookEmptyCollection:
    """Tests for removing from a collection with no books."""

    def test_returns_false_on_empty_collection(self, collection):
        result = collection.remove_book("Any Title")
        assert result is False

    def test_collection_remains_empty(self, collection):
        collection.remove_book("Any Title")
        assert len(collection.books) == 0


class TestRemoveBookInputValidation:
    """Tests for empty / whitespace title validation."""

    @pytest.mark.parametrize("invalid_title", [
        "",
        "   ",
        "\t",
        "\n",
    ])
    def test_empty_or_whitespace_raises_value_error(self, collection, invalid_title):
        with pytest.raises(ValueError, match="Title cannot be empty"):
            collection.remove_book(invalid_title)

    def test_none_title_raises_error(self, collection):
        with pytest.raises((ValueError, TypeError)):
            collection.remove_book(None)
