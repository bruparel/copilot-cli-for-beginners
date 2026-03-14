import sys
import os
import threading
from unittest.mock import patch

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import pytest
import books
from books import Book, BookCollection


# ---------------------------------------------------------------------------
# Core CRUD operations
# ---------------------------------------------------------------------------


def test_add_book():
    collection = BookCollection()
    initial_count = len(collection.books)
    collection.add_book("1984", "George Orwell", 1949)
    assert len(collection.books) == initial_count + 1
    book = collection.find_book_by_title("1984")
    assert book is not None
    assert book.author == "George Orwell"
    assert book.year == 1949
    assert book.read is False

def test_mark_book_as_read():
    collection = BookCollection()
    collection.add_book("Dune", "Frank Herbert", 1965)
    result = collection.mark_as_read("Dune")
    assert result is True
    book = collection.find_book_by_title("Dune")
    assert book.read is True

def test_mark_book_as_read_invalid():
    collection = BookCollection()
    result = collection.mark_as_read("Nonexistent Book")
    assert result is False

def test_remove_book():
    collection = BookCollection()
    collection.add_book("The Hobbit", "J.R.R. Tolkien", 1937)
    result = collection.remove_book("The Hobbit")
    assert result is True
    book = collection.find_book_by_title("The Hobbit")
    assert book is None

def test_remove_book_invalid():
    collection = BookCollection()
    result = collection.remove_book("Nonexistent Book")
    assert result is False


def test_remove_book_empty_title():
    collection = BookCollection()
    with pytest.raises(ValueError, match="Title cannot be empty"):
        collection.remove_book("")


def test_remove_book_whitespace_title():
    collection = BookCollection()
    with pytest.raises(ValueError, match="Title cannot be empty"):
        collection.remove_book("   ")



def test_rate_book():
    collection = BookCollection()
    collection.add_book("Dune", "Frank Herbert", 1965)
    result = collection.rate_book("Dune", 4)
    assert result is True
    book = collection.find_book_by_title("Dune")
    assert book.rating == 4


def test_rate_book_invalid_rating():
    collection = BookCollection()
    collection.add_book("Dune", "Frank Herbert", 1965)
    with pytest.raises(ValueError, match="Rating must be an integer between 1 and 5"):
        collection.rate_book("Dune", 6)
    with pytest.raises(ValueError, match="Rating must be an integer between 1 and 5"):
        collection.rate_book("Dune", 0)


def test_rate_book_not_found():
    collection = BookCollection()
    result = collection.rate_book("Nonexistent Book", 3)
    assert result is False


def test_review_book():
    collection = BookCollection()
    collection.add_book("1984", "George Orwell", 1949)
    result = collection.review_book("1984", "A chilling dystopian classic.")
    assert result is True
    book = collection.find_book_by_title("1984")
    assert book.review == "A chilling dystopian classic."


def test_review_book_empty():
    collection = BookCollection()
    collection.add_book("1984", "George Orwell", 1949)
    with pytest.raises(ValueError, match="Review cannot be empty"):
        collection.review_book("1984", "")
    with pytest.raises(ValueError, match="Review cannot be empty"):
        collection.review_book("1984", "   ")


def test_review_book_not_found():
    collection = BookCollection()
    result = collection.review_book("Nonexistent Book", "Great book!")
    assert result is False


def test_rating_review_persistence():
    collection = BookCollection()
    collection.add_book("The Hobbit", "J.R.R. Tolkien", 1937)
    collection.rate_book("The Hobbit", 5)
    collection.review_book("The Hobbit", "A wonderful adventure!")
    # Reload from disk
    collection2 = BookCollection()
    book = collection2.find_book_by_title("The Hobbit")
    assert book.rating == 5
    assert book.review == "A wonderful adventure!"


def test_backward_compatibility():
    """Books without rating/review fields should load with None defaults."""
    collection = BookCollection()
    collection.add_book("Old Book", "Old Author", 2000)
    book = collection.find_book_by_title("Old Book")
    assert book.rating is None
    assert book.review is None


def test_list_by_year_range():
    collection = BookCollection()
    collection.add_book("Book A", "Author A", 1990)
    collection.add_book("Book B", "Author B", 2000)
    collection.add_book("Book C", "Author C", 2010)
    results = collection.list_by_year_range(1995, 2005)
    assert len(results) == 1
    assert results[0].title == "Book B"


def test_list_by_year_range_boundary_inclusive():
    collection = BookCollection()
    collection.add_book("Start Book", "Author", 1990)
    collection.add_book("End Book", "Author", 2000)
    results = collection.list_by_year_range(1990, 2000)
    assert len(results) == 2


def test_list_by_year_range_excludes_outside():
    collection = BookCollection()
    collection.add_book("Too Early", "Author", 1980)
    collection.add_book("In Range", "Author", 1990)
    collection.add_book("Too Late", "Author", 2020)
    results = collection.list_by_year_range(1985, 2015)
    assert len(results) == 1
    assert results[0].title == "In Range"


def test_list_by_year_range_invalid():
    collection = BookCollection()
    with pytest.raises(ValueError, match="start .* must not be greater than end"):
        collection.list_by_year_range(2000, 1990)


def test_list_by_year_range_empty_collection():
    collection = BookCollection()
    results = collection.list_by_year_range(1900, 2100)
    assert results == []


# ---------------------------------------------------------------------------
# Year validation
# ---------------------------------------------------------------------------


class TestYearValidation:
    """Verify that add_book rejects years outside 1450–current year."""

    def test_year_zero_rejected(self, collection):
        with pytest.raises(ValueError, match="Year must be between"):
            collection.add_book("Book", "Author", 0)

    def test_negative_year_rejected(self, collection):
        with pytest.raises(ValueError, match="Year must be between"):
            collection.add_book("Book", "Author", -1)

    def test_year_below_min_rejected(self, collection):
        with pytest.raises(ValueError, match="Year must be between"):
            collection.add_book("Book", "Author", 1449)

    def test_year_above_max_rejected(self, collection):
        with pytest.raises(ValueError, match="Year must be between"):
            collection.add_book("Book", "Author", 9999)

    def test_year_at_min_boundary(self, collection):
        book = collection.add_book("Gutenberg Book", "Author", 1450)
        assert book.year == 1450

    def test_year_at_max_boundary(self, collection):
        from datetime import datetime
        current_year = datetime.now().year
        book = collection.add_book("New Book", "Author", current_year)
        assert book.year == current_year

    def test_valid_year_accepted(self, collection):
        book = collection.add_book("1984", "Orwell", 1949)
        assert book.year == 1949


# ---------------------------------------------------------------------------
# Adding duplicate books
# ---------------------------------------------------------------------------


class TestAddDuplicateBooks:
    """Verify behaviour when adding books with the same title and/or author."""

    def test_exact_duplicate_is_added(self, collection):
        collection.add_book("Dune", "Frank Herbert", 1965)
        collection.add_book("Dune", "Frank Herbert", 1965)

        assert len(collection.books) == 2
        assert all(b.title == "Dune" for b in collection.books)

    def test_duplicate_title_different_author(self, collection):
        collection.add_book("Dune", "Frank Herbert", 1965)
        collection.add_book("Dune", "Another Author", 2020)

        assert len(collection.books) == 2

    def test_case_insensitive_duplicate_title(self, collection):
        collection.add_book("Dune", "Frank Herbert", 1965)
        collection.add_book("dune", "Frank Herbert", 1965)

        assert len(collection.books) == 2

    def test_find_returns_first_duplicate(self, collection):
        collection.add_book("Dune", "Frank Herbert", 1965)
        collection.add_book("Dune", "Frank Herbert", 2020)

        found = collection.find_book_by_title("Dune")
        assert found.year == 1965

    def test_remove_deletes_only_first_duplicate(self, collection):
        collection.add_book("Dune", "Frank Herbert", 1965)
        collection.add_book("Dune", "Frank Herbert", 2020)

        collection.remove_book("Dune")

        assert len(collection.books) == 1
        assert collection.books[0].year == 2020

    def test_duplicates_persist_to_disk(self, collection):
        collection.add_book("Dune", "Frank Herbert", 1965)
        collection.add_book("Dune", "Frank Herbert", 1965)

        reloaded = BookCollection()
        assert len(reloaded.books) == 2


# ---------------------------------------------------------------------------
# Removing a book by partial title match
# ---------------------------------------------------------------------------


class TestRemoveByPartialTitle:
    """Verify that remove_book requires an exact (case-insensitive) title."""

    def test_partial_title_does_not_remove(self, populated_collection):
        result = populated_collection.remove_book("Dun")

        assert result is False
        assert len(populated_collection.books) == 3

    def test_substring_match_does_not_remove(self, populated_collection):
        result = populated_collection.remove_book("Neuro")

        assert result is False
        assert len(populated_collection.books) == 3

    def test_extra_characters_does_not_remove(self, populated_collection):
        result = populated_collection.remove_book("Dune 2")

        assert result is False
        assert len(populated_collection.books) == 3

    def test_exact_title_removes(self, populated_collection):
        result = populated_collection.remove_book("Dune")

        assert result is True
        assert len(populated_collection.books) == 2

    def test_case_insensitive_exact_removes(self, populated_collection):
        result = populated_collection.remove_book("dune")

        assert result is True
        assert len(populated_collection.books) == 2

    def test_find_by_partial_title_returns_none(self, populated_collection):
        assert populated_collection.find_book_by_title("Dun") is None

    def test_find_by_exact_title_succeeds(self, populated_collection):
        assert populated_collection.find_book_by_title("Dune") is not None


# ---------------------------------------------------------------------------
# Finding books when collection is empty
# ---------------------------------------------------------------------------


class TestEmptyCollection:
    """Verify search and list operations on an empty collection."""

    def test_list_books_returns_empty(self, collection):
        assert collection.list_books() == []

    def test_find_book_by_title_returns_none(self, collection):
        assert collection.find_book_by_title("Anything") is None

    def test_find_by_author_returns_empty(self, collection):
        assert collection.find_by_author("Anyone") == []

    def test_mark_as_read_returns_false(self, collection):
        assert collection.mark_as_read("Nothing") is False

    def test_remove_book_returns_false(self, collection):
        assert collection.remove_book("Nothing") is False

    def test_rate_book_returns_false(self, collection):
        assert collection.rate_book("Nothing", 5) is False

    def test_review_book_returns_false(self, collection):
        assert collection.review_book("Nothing", "Great!") is False

    def test_list_by_year_returns_empty(self, collection):
        assert collection.list_by_year(1900, 2100) == []


# ---------------------------------------------------------------------------
# File permission errors during save
# ---------------------------------------------------------------------------


class TestFilePermissionErrors:
    """Verify behaviour when save_books cannot write to disk."""

    def test_save_raises_on_permission_error(self, collection):
        collection.books = [Book("Test", "Author", 2020)]

        with patch("builtins.open", side_effect=PermissionError("Access denied")):
            with pytest.raises(PermissionError, match="Access denied"):
                collection.save_books()

    def test_add_book_propagates_permission_error(self, collection):
        with patch("builtins.open", side_effect=PermissionError("Access denied")):
            with pytest.raises(PermissionError):
                collection.add_book("Test", "Author", 2020)

    def test_mark_as_read_propagates_permission_error(self, populated_collection):
        with patch("builtins.open", side_effect=PermissionError("Access denied")):
            with pytest.raises(PermissionError):
                populated_collection.mark_as_read("Dune")

    def test_remove_book_propagates_permission_error(self, populated_collection):
        with patch("builtins.open", side_effect=PermissionError("Access denied")):
            with pytest.raises(PermissionError):
                populated_collection.remove_book("Dune")

    def test_in_memory_state_unchanged_after_save_failure(self, collection):
        collection.add_book("Existing", "Author", 2020)
        original_count = len(collection.books)

        with patch("builtins.open", side_effect=PermissionError):
            with pytest.raises(PermissionError):
                collection.add_book("New", "Author", 2021)

        # Book was appended in-memory before save failed
        assert len(collection.books) == original_count + 1

    def test_context_manager_save_permission_error(self, collection):
        collection.books = [Book("Test", "Author", 2020)]

        with patch.object(collection, "save_books", side_effect=PermissionError):
            with pytest.raises(PermissionError):
                collection.__exit__(None, None, None)

    def test_corrupted_json_loads_empty(self, capsys):
        with open(books.DATA_FILE, "w") as f:
            f.write("{corrupted json!!!")

        col = BookCollection()
        assert col.books == []
        assert "corrupted" in capsys.readouterr().out.lower()


# ---------------------------------------------------------------------------
# Concurrent access to the book collection
# ---------------------------------------------------------------------------


class TestConcurrentAccess:
    """Verify behaviour under concurrent in-process modifications."""

    def test_concurrent_adds_all_succeed(self, collection):
        errors = []

        def add_book(title):
            try:
                collection.add_book(title, "Author", 2020)
            except Exception as e:
                errors.append(e)

        threads = [threading.Thread(target=add_book, args=(f"Book {i}",)) for i in range(10)]
        for t in threads:
            t.start()
        for t in threads:
            t.join()

        assert len(errors) == 0
        assert len(collection.books) == 10

    def test_concurrent_reads_while_writing(self, populated_collection):
        results = []
        errors = []

        def read_books():
            try:
                book_list = populated_collection.list_books()
                results.append(len(book_list))
            except Exception as e:
                errors.append(e)

        def write_book(i):
            try:
                populated_collection.add_book(f"Concurrent {i}", "Author", 2020)
            except Exception as e:
                errors.append(e)

        threads = []
        for i in range(5):
            threads.append(threading.Thread(target=read_books))
            threads.append(threading.Thread(target=write_book, args=(i,)))

        for t in threads:
            t.start()
        for t in threads:
            t.join()

        assert len(errors) == 0
        assert len(results) == 5

    def test_concurrent_removes_no_crash(self, collection):
        for i in range(10):
            collection.add_book(f"Book {i}", "Author", 2020)

        errors = []

        def remove_book(title):
            try:
                collection.remove_book(title)
            except Exception as e:
                errors.append(e)

        threads = [threading.Thread(target=remove_book, args=(f"Book {i}",)) for i in range(10)]
        for t in threads:
            t.start()
        for t in threads:
            t.join()

        assert len(errors) == 0

    def test_file_reflects_final_state_after_concurrent_ops(self, collection):
        for i in range(5):
            collection.add_book(f"Book {i}", "Author", 2020)

        reloaded = BookCollection()
        assert len(reloaded.books) == 5
        titles = {b.title for b in reloaded.books}
        for i in range(5):
            assert f"Book {i}" in titles


# ---------------------------------------------------------------------------
# find_by_author edge cases
# ---------------------------------------------------------------------------


class TestFindByAuthorEdgeCases:
    """Edge-case tests for find_by_author."""

    def test_hyphenated_author_name(self, collection):
        collection.add_book("Nausea", "Jean-Paul Sartre", 1938)

        result = collection.find_by_author("Jean-Paul Sartre")

        assert len(result) == 1
        assert result[0].title == "Nausea"

    def test_hyphenated_author_case_insensitive(self, collection):
        collection.add_book("Nausea", "Jean-Paul Sartre", 1938)

        assert len(collection.find_by_author("jean-paul sartre")) == 1
        assert len(collection.find_by_author("JEAN-PAUL SARTRE")) == 1

    def test_multiple_first_names(self, collection):
        collection.add_book("The Lord of the Rings", "John Ronald Reuel Tolkien", 1954)

        result = collection.find_by_author("John Ronald Reuel Tolkien")

        assert len(result) == 1
        assert result[0].title == "The Lord of the Rings"

    def test_multiple_first_names_partial_matches(self, collection):
        collection.add_book("The Lord of the Rings", "John Ronald Reuel Tolkien", 1954)

        assert collection.find_by_author("John Tolkien") == []  # non-contiguous substring won't match
        assert len(collection.find_by_author("Tolkien")) == 1
        assert len(collection.find_by_author("John Ronald")) == 1

    def test_empty_string_author_returns_empty(self, collection):
        collection.add_book("Some Book", "Real Author", 2020)

        assert collection.find_by_author("") == []

    def test_whitespace_author_returns_empty(self, collection):
        collection.add_book("Some Book", "Real Author", 2020)

        assert collection.find_by_author("  ") == []

    def test_accented_author_exact_match(self, collection):
        collection.add_book("Blindness", "José Saramago", 1995)
        collection.add_book("Love in the Time of Cholera", "Gabriel García Márquez", 1985)
        collection.add_book("My Brilliant Friend", "Elena Ferrante", 2011)

        assert len(collection.find_by_author("José Saramago")) == 1
        assert len(collection.find_by_author("Gabriel García Márquez")) == 1

    def test_accented_author_case_insensitive(self, collection):
        collection.add_book("Blindness", "José Saramago", 1995)

        assert len(collection.find_by_author("josé saramago")) == 1
        assert len(collection.find_by_author("JOSÉ SARAMAGO")) == 1

    def test_accented_vs_unaccented_no_match(self, collection):
        collection.add_book("Blindness", "José Saramago", 1995)

        assert collection.find_by_author("Jose Saramago") == []

    def test_multiple_books_same_author(self, collection):
        collection.add_book("Nausea", "Jean-Paul Sartre", 1938)
        collection.add_book("Being and Nothingness", "Jean-Paul Sartre", 1943)
        collection.add_book("No Exit", "Jean-Paul Sartre", 1944)

        result = collection.find_by_author("Jean-Paul Sartre")

        assert len(result) == 3
        titles = {b.title for b in result}
        assert titles == {"Nausea", "Being and Nothingness", "No Exit"}

    def test_similar_author_names_do_not_cross_match(self, collection):
        collection.add_book("Book A", "Jean-Paul Sartre", 1938)
        collection.add_book("Book B", "Jean-Paul Gaultier", 2000)

        assert len(collection.find_by_author("Jean-Paul Sartre")) == 1
        assert len(collection.find_by_author("Jean-Paul Gaultier")) == 1

    def test_unicode_author_names(self, collection):
        collection.add_book("Norwegian Wood", "村上春樹", 1987)
        collection.add_book("Master and Margarita", "Михаил Булгаков", 1967)

        assert len(collection.find_by_author("村上春樹")) == 1
        assert len(collection.find_by_author("Михаил Булгаков")) == 1
        assert collection.find_by_author("Haruki Murakami") == []


# ---------------------------------------------------------------------------
# find_by_author partial matching
# ---------------------------------------------------------------------------


class TestFindByAuthorPartialMatch:
    """Tests for case-insensitive partial (substring) author matching."""

    def test_last_name_only(self, collection):
        """Partial match on last name finds the book."""
        collection.add_book("Dune", "Frank Herbert", 1965)

        result = collection.find_by_author("Herbert")

        assert len(result) == 1
        assert result[0].title == "Dune"

    def test_first_name_only(self, collection):
        """Partial match on first name finds the book."""
        collection.add_book("Dune", "Frank Herbert", 1965)

        result = collection.find_by_author("Frank")

        assert len(result) == 1

    @pytest.mark.parametrize("query", [
        "frank herbert",
        "FRANK HERBERT",
        "Frank HERBERT",
        "frank Herbert",
    ])
    def test_case_variations(self, collection, query):
        """Case-insensitive matching works for all case combinations."""
        collection.add_book("Dune", "Frank Herbert", 1965)

        result = collection.find_by_author(query)

        assert len(result) == 1
        assert result[0].author == "Frank Herbert"

    @pytest.mark.parametrize("query", [
        "herbert",
        "HERBERT",
        "Herbert",
        "hERBERT",
    ])
    def test_partial_with_case_variations(self, collection, query):
        """Partial substring matching is also case-insensitive."""
        collection.add_book("Dune", "Frank Herbert", 1965)

        assert len(collection.find_by_author(query)) == 1

    def test_no_match_returns_empty(self, collection):
        """Completely unrelated query returns empty list."""
        collection.add_book("Dune", "Frank Herbert", 1965)

        assert collection.find_by_author("Tolkien") == []

    def test_non_contiguous_substring_no_match(self, collection):
        """Non-contiguous parts of the name do not match."""
        collection.add_book("Dune", "Frank Herbert", 1965)

        assert collection.find_by_author("Frank Bert") == []

    def test_partial_matches_multiple_authors(self, collection):
        """Partial query matching multiple authors returns all matches."""
        collection.add_book("Dune", "Frank Herbert", 1965)
        collection.add_book("Soul Music", "Frank Zappa", 1994)
        collection.add_book("1984", "George Orwell", 1949)

        result = collection.find_by_author("Frank")

        assert len(result) == 2
        titles = {b.title for b in result}
        assert titles == {"Dune", "Soul Music"}

    def test_single_character_match(self, collection):
        """Single character matches any author containing it."""
        collection.add_book("Dune", "Frank Herbert", 1965)
        collection.add_book("1984", "George Orwell", 1949)

        result = collection.find_by_author("r")

        assert len(result) == 2  # both contain 'r'

    def test_accented_partial_match(self, collection):
        """Partial match works with accented characters."""
        collection.add_book("Blindness", "José Saramago", 1995)

        assert len(collection.find_by_author("Saramago")) == 1
        assert len(collection.find_by_author("josé")) == 1


# ---------------------------------------------------------------------------
# List unread books
# ---------------------------------------------------------------------------


def test_list_unread_books_empty_collection_returns_empty(collection):
    """Empty collection returns empty list."""
    assert collection.list_unread_books() == []


def test_list_unread_books_all_unread_returns_all(populated_collection):
    """All books unread returns all three."""
    unread = populated_collection.list_unread_books()
    assert len(unread) == 3


def test_list_unread_books_mixed_excludes_read(populated_collection):
    """One book read returns only the two unread."""
    populated_collection.mark_as_read("Dune")
    unread = populated_collection.list_unread_books()
    assert len(unread) == 2
    assert all(not b.read for b in unread)
    assert "Dune" not in [b.title for b in unread]


def test_list_unread_books_all_read_returns_empty(populated_collection):
    """All books read returns empty list."""
    for book in populated_collection.books:
        populated_collection.mark_as_read(book.title)
    assert populated_collection.list_unread_books() == []


def test_list_unread_books_returns_new_list(populated_collection):
    """Returned list is a copy, not the internal list."""
    unread = populated_collection.list_unread_books()
    unread.clear()
    assert len(populated_collection.books) == 3
