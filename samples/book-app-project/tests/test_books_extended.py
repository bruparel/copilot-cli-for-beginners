"""Extended tests capturing current behavior of books.py before refactoring.

These tests complement test_books.py by covering:
- add_book: author validation, year edge cases, return value
- find_book_by_title: case-insensitivity, missing book
- find_by_author: case-insensitivity, multiple matches, empty result
- list_books: empty and populated collection
- list_by_year: identical behavior to list_by_year_range (documents duplication)
- mark_as_read: idempotency, case-insensitive lookup
- remove_book: case-insensitive lookup, already-removed book
- rate_book: boundary values, float/string/None input
- review_book: whitespace stripping, overwrite behavior
- load_books / save_books: persistence, corrupt JSON, missing file
- BookCollection.__init__: starts empty when no file exists
"""
import json
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import pytest
import books
from books import Book, BookCollection
from dataclasses import asdict


# ---------------------------------------------------------------------------
# Shared fixture
# ---------------------------------------------------------------------------

@pytest.fixture(autouse=True)
def use_temp_data_file(tmp_path, monkeypatch):
    """Redirect DATA_FILE to a fresh temp path for every test."""
    temp_file = tmp_path / "data.json"
    temp_file.write_text("[]")
    monkeypatch.setattr(books, "DATA_FILE", str(temp_file))


@pytest.fixture
def collection():
    return BookCollection()


@pytest.fixture
def collection_with_books():
    col = BookCollection()
    col.add_book("1984", "George Orwell", 1949)
    col.add_book("Animal Farm", "George Orwell", 1945)
    col.add_book("Dune", "Frank Herbert", 1965)
    return col


# ---------------------------------------------------------------------------
# Book dataclass
# ---------------------------------------------------------------------------

class TestBook:
    """Tests for the Book dataclass defaults and construction."""

    def test_required_fields(self):
        book = Book(title="Test", author="Author", year=2000)
        assert book.title == "Test"
        assert book.author == "Author"
        assert book.year == 2000

    def test_defaults(self):
        book = Book(title="Test", author="Author", year=2000)
        assert book.read is False
        assert book.rating is None
        assert book.review is None

    def test_explicit_values(self):
        book = Book(title="T", author="A", year=2000, read=True, rating=4, review="Good")
        assert book.read is True
        assert book.rating == 4
        assert book.review == "Good"


# ---------------------------------------------------------------------------
# BookCollection.__init__ / load_books / save_books
# ---------------------------------------------------------------------------

class TestInit:
    """Tests for initialisation and persistence."""

    def test_starts_empty_when_no_file(self, tmp_path, monkeypatch):
        monkeypatch.setattr(books, "DATA_FILE", str(tmp_path / "nonexistent.json"))
        col = BookCollection()
        assert col.books == []

    def test_loads_existing_data(self, collection):
        collection.add_book("Loaded Book", "Author", 2000)
        col2 = BookCollection()
        assert col2.find_book_by_title("Loaded Book") is not None

    def test_corrupt_json_starts_empty(self, tmp_path, monkeypatch, capsys):
        bad_file = tmp_path / "data.json"
        bad_file.write_text("{not valid json}")
        monkeypatch.setattr(books, "DATA_FILE", str(bad_file))
        col = BookCollection()
        assert col.books == []
        assert "corrupted" in capsys.readouterr().out

    def test_save_and_reload_preserves_all_fields(self, collection):
        collection.add_book("Full Book", "Author", 1999)
        book = collection.find_book_by_title("Full Book")
        book.read = True
        book.rating = 3
        book.review = "Nice"
        collection.save_books()

        col2 = BookCollection()
        b = col2.find_book_by_title("Full Book")
        assert b.read is True
        assert b.rating == 3
        assert b.review == "Nice"

    def test_save_produces_valid_json(self, collection, tmp_path):
        collection.add_book("Test", "Author", 2020)
        with open(books.DATA_FILE) as f:
            data = json.load(f)
        assert isinstance(data, list)
        assert data[0]["title"] == "Test"


# ---------------------------------------------------------------------------
# add_book
# ---------------------------------------------------------------------------

class TestAddBook:
    """Tests for BookCollection.add_book."""

    def test_returns_book_instance(self, collection):
        result = collection.add_book("New Book", "Author", 2020)
        assert isinstance(result, Book)

    def test_returned_book_has_correct_fields(self, collection):
        book = collection.add_book("Title", "Author Name", 1999)
        assert book.title == "Title"
        assert book.author == "Author Name"
        assert book.year == 1999
        assert book.read is False

    def test_book_appears_in_list(self, collection):
        collection.add_book("Title", "Author", 2000)
        assert collection.find_book_by_title("Title") is not None

    def test_empty_title_raises(self, collection):
        with pytest.raises(ValueError, match="Title cannot be empty"):
            collection.add_book("", "Author", 2000)

    def test_whitespace_only_title_raises(self, collection):
        with pytest.raises(ValueError, match="Title cannot be empty"):
            collection.add_book("   ", "Author", 2000)

    def test_empty_author_accepted(self, collection):
        """Current behavior: empty author is NOT validated — documents the gap."""
        book = collection.add_book("Title", "", 2000)
        assert book.author == ""

    def test_zero_year_accepted(self, collection):
        """Current behavior: year=0 is not validated — documents the gap."""
        book = collection.add_book("Title", "Author", 0)
        assert book.year == 0

    def test_negative_year_accepted(self, collection):
        """Current behavior: negative year is not validated — documents the gap."""
        book = collection.add_book("Title", "Author", -500)
        assert book.year == -500

    def test_multiple_books_added(self, collection):
        collection.add_book("Book A", "Author", 2000)
        collection.add_book("Book B", "Author", 2001)
        assert len(collection.list_books()) == 2

    def test_duplicate_titles_both_added(self, collection):
        """Current behavior: duplicate titles are not prevented."""
        collection.add_book("Same Title", "Author A", 2000)
        collection.add_book("Same Title", "Author B", 2001)
        assert len(collection.list_books()) == 2


# ---------------------------------------------------------------------------
# list_books
# ---------------------------------------------------------------------------

class TestListBooks:
    def test_empty_collection(self, collection):
        assert collection.list_books() == []

    def test_returns_all_books(self, collection_with_books):
        assert len(collection_with_books.list_books()) == 3

    def test_returns_same_objects(self, collection):
        collection.add_book("T", "A", 2000)
        books_list = collection.list_books()
        assert books_list is collection.books


# ---------------------------------------------------------------------------
# find_book_by_title
# ---------------------------------------------------------------------------

class TestFindBookByTitle:
    def test_exact_match(self, collection):
        collection.add_book("Dune", "Frank Herbert", 1965)
        assert collection.find_book_by_title("Dune") is not None

    def test_case_insensitive(self, collection):
        collection.add_book("Dune", "Frank Herbert", 1965)
        assert collection.find_book_by_title("dune") is not None
        assert collection.find_book_by_title("DUNE") is not None

    def test_returns_none_when_missing(self, collection):
        assert collection.find_book_by_title("Nonexistent") is None

    def test_returns_correct_book(self, collection_with_books):
        book = collection_with_books.find_book_by_title("1984")
        assert book.author == "George Orwell"
        assert book.year == 1949


# ---------------------------------------------------------------------------
# find_by_author
# ---------------------------------------------------------------------------

class TestFindByAuthor:
    def test_finds_single_match(self, collection):
        collection.add_book("Dune", "Frank Herbert", 1965)
        results = collection.find_by_author("Frank Herbert")
        assert len(results) == 1

    def test_finds_multiple_books_same_author(self, collection_with_books):
        results = collection_with_books.find_by_author("George Orwell")
        assert len(results) == 2

    def test_case_insensitive(self, collection):
        collection.add_book("Dune", "Frank Herbert", 1965)
        assert len(collection.find_by_author("frank herbert")) == 1
        assert len(collection.find_by_author("FRANK HERBERT")) == 1

    def test_returns_empty_list_when_no_match(self, collection):
        assert collection.find_by_author("Unknown") == []

    def test_empty_collection(self, collection):
        assert collection.find_by_author("Anyone") == []

    def test_partial_author_name_not_matched(self, collection):
        """Current behavior: partial names are not matched."""
        collection.add_book("Dune", "Frank Herbert", 1965)
        assert collection.find_by_author("Frank") == []


# ---------------------------------------------------------------------------
# list_by_year and list_by_year_range (documents identical behavior)
# ---------------------------------------------------------------------------

class TestListByYear:
    @pytest.mark.parametrize("method_name", ["list_by_year", "list_by_year_range"])
    def test_returns_books_in_range(self, collection, method_name):
        collection.add_book("Old", "A", 1950)
        collection.add_book("Mid", "A", 1980)
        collection.add_book("New", "A", 2010)
        result = getattr(collection, method_name)(1960, 1990)
        assert len(result) == 1
        assert result[0].title == "Mid"

    @pytest.mark.parametrize("method_name", ["list_by_year", "list_by_year_range"])
    def test_inclusive_boundaries(self, collection, method_name):
        collection.add_book("Start", "A", 1900)
        collection.add_book("End", "A", 2000)
        result = getattr(collection, method_name)(1900, 2000)
        assert len(result) == 2

    @pytest.mark.parametrize("method_name", ["list_by_year", "list_by_year_range"])
    def test_invalid_range_raises(self, collection, method_name):
        with pytest.raises(ValueError, match="must not be greater than end"):
            getattr(collection, method_name)(2000, 1900)

    @pytest.mark.parametrize("method_name", ["list_by_year", "list_by_year_range"])
    def test_empty_result(self, collection, method_name):
        collection.add_book("Book", "A", 1800)
        result = getattr(collection, method_name)(1900, 2000)
        assert result == []

    def test_list_by_year_and_range_produce_same_results(self, collection_with_books):
        """Documents that list_by_year and list_by_year_range are identical."""
        r1 = collection_with_books.list_by_year(1940, 1960)
        r2 = collection_with_books.list_by_year_range(1940, 1960)
        assert [b.title for b in r1] == [b.title for b in r2]


# ---------------------------------------------------------------------------
# mark_as_read
# ---------------------------------------------------------------------------

class TestMarkAsRead:
    def test_marks_book_read(self, collection):
        collection.add_book("Test", "Author", 2000)
        assert collection.mark_as_read("Test") is True
        assert collection.find_book_by_title("Test").read is True

    def test_returns_false_for_missing_book(self, collection):
        assert collection.mark_as_read("Nonexistent") is False

    def test_case_insensitive(self, collection):
        collection.add_book("Dune", "Frank Herbert", 1965)
        assert collection.mark_as_read("dune") is True
        assert collection.find_book_by_title("Dune").read is True

    def test_idempotent(self, collection):
        """Marking an already-read book as read again succeeds without error."""
        collection.add_book("Test", "Author", 2000)
        collection.mark_as_read("Test")
        result = collection.mark_as_read("Test")
        assert result is True
        assert collection.find_book_by_title("Test").read is True

    def test_persists_to_disk(self, collection):
        collection.add_book("Test", "Author", 2000)
        collection.mark_as_read("Test")
        col2 = BookCollection()
        assert col2.find_book_by_title("Test").read is True


# ---------------------------------------------------------------------------
# remove_book
# ---------------------------------------------------------------------------

class TestRemoveBook:
    def test_removes_existing_book(self, collection):
        collection.add_book("Test", "Author", 2000)
        assert collection.remove_book("Test") is True
        assert collection.find_book_by_title("Test") is None

    def test_returns_false_for_missing_book(self, collection):
        assert collection.remove_book("Nonexistent") is False

    def test_case_insensitive(self, collection):
        collection.add_book("Dune", "Frank Herbert", 1965)
        assert collection.remove_book("dune") is True

    def test_only_removes_target(self, collection_with_books):
        collection_with_books.remove_book("Dune")
        assert collection_with_books.find_book_by_title("1984") is not None
        assert collection_with_books.find_book_by_title("Animal Farm") is not None

    def test_persists_removal_to_disk(self, collection):
        collection.add_book("Test", "Author", 2000)
        collection.remove_book("Test")
        col2 = BookCollection()
        assert col2.find_book_by_title("Test") is None

    def test_removing_twice_returns_false_second_time(self, collection):
        collection.add_book("Test", "Author", 2000)
        collection.remove_book("Test")
        assert collection.remove_book("Test") is False


# ---------------------------------------------------------------------------
# rate_book
# ---------------------------------------------------------------------------

class TestRateBook:
    @pytest.mark.parametrize("rating", [1, 2, 3, 4, 5])
    def test_valid_ratings(self, collection, rating):
        collection.add_book("Test", "Author", 2000)
        assert collection.rate_book("Test", rating) is True
        assert collection.find_book_by_title("Test").rating == rating

    @pytest.mark.parametrize("bad_rating", [0, 6, -1, 100])
    def test_out_of_range_raises(self, collection, bad_rating):
        collection.add_book("Test", "Author", 2000)
        with pytest.raises(ValueError, match="Rating must be an integer between 1 and 5"):
            collection.rate_book("Test", bad_rating)

    @pytest.mark.parametrize("bad_type", ["3", 3.5, None, True])
    def test_non_integer_type_raises(self, collection, bad_type):
        """Current behavior: non-int types raise ValueError."""
        collection.add_book("Test", "Author", 2000)
        # bool is a subclass of int in Python; True == 1 passes range check
        if isinstance(bad_type, bool):
            pytest.skip("bool is int subclass — passes isinstance check")
        with pytest.raises((ValueError, TypeError)):
            collection.rate_book("Test", bad_type)

    def test_returns_false_for_missing_book(self, collection):
        assert collection.rate_book("Nonexistent", 3) is False

    def test_rating_can_be_overwritten(self, collection):
        collection.add_book("Test", "Author", 2000)
        collection.rate_book("Test", 3)
        collection.rate_book("Test", 5)
        assert collection.find_book_by_title("Test").rating == 5

    def test_persists_to_disk(self, collection):
        collection.add_book("Test", "Author", 2000)
        collection.rate_book("Test", 4)
        col2 = BookCollection()
        assert col2.find_book_by_title("Test").rating == 4


# ---------------------------------------------------------------------------
# review_book
# ---------------------------------------------------------------------------

class TestReviewBook:
    def test_adds_review(self, collection):
        collection.add_book("Test", "Author", 2000)
        assert collection.review_book("Test", "Great read!") is True
        assert collection.find_book_by_title("Test").review == "Great read!"

    def test_strips_whitespace(self, collection):
        collection.add_book("Test", "Author", 2000)
        collection.review_book("Test", "  padded  ")
        assert collection.find_book_by_title("Test").review == "padded"

    def test_empty_string_raises(self, collection):
        collection.add_book("Test", "Author", 2000)
        with pytest.raises(ValueError, match="Review cannot be empty"):
            collection.review_book("Test", "")

    def test_whitespace_only_raises(self, collection):
        collection.add_book("Test", "Author", 2000)
        with pytest.raises(ValueError, match="Review cannot be empty"):
            collection.review_book("Test", "   ")

    def test_returns_false_for_missing_book(self, collection):
        assert collection.review_book("Nonexistent", "Nice") is False

    def test_review_can_be_overwritten(self, collection):
        collection.add_book("Test", "Author", 2000)
        collection.review_book("Test", "First review")
        collection.review_book("Test", "Updated review")
        assert collection.find_book_by_title("Test").review == "Updated review"

    def test_persists_to_disk(self, collection):
        collection.add_book("Test", "Author", 2000)
        collection.review_book("Test", "Persistent review")
        col2 = BookCollection()
        assert col2.find_book_by_title("Test").review == "Persistent review"

    def test_case_insensitive_title_lookup(self, collection):
        collection.add_book("Dune", "Frank Herbert", 1965)
        assert collection.review_book("dune", "Epic!") is True


# ---------------------------------------------------------------------------
# Context manager protocol
# ---------------------------------------------------------------------------

class TestContextManager:
    """Tests for BookCollection.__enter__ / __exit__."""

    def test_enter_returns_collection(self):
        with BookCollection() as col:
            assert isinstance(col, BookCollection)

    def test_books_accessible_inside_block(self):
        with BookCollection() as col:
            col.add_book("Dune", "Frank Herbert", 1965)
            assert col.find_book_by_title("Dune") is not None

    def test_clean_exit_saves_to_disk(self):
        with BookCollection() as col:
            col.add_book("Context Book", "Author", 2020)
            # Manually undo the auto-save done by add_book so we can test
            # that __exit__ saves independently.
            import json
            with open(books.DATA_FILE, "w") as f:
                json.dump([], f)

        # __exit__ should have saved the in-memory state
        col2 = BookCollection()
        assert col2.find_book_by_title("Context Book") is not None

    def test_exception_exit_does_not_save(self):
        with BookCollection() as col:
            col.add_book("Saved First", "Author", 2020)

        # Confirm baseline persisted
        col2 = BookCollection()
        assert col2.find_book_by_title("Saved First") is not None

        # Now modify in-memory inside a block that raises — disk must be untouched
        try:
            with BookCollection() as col3:
                col3.add_book("Should Not Persist", "Author", 2021)
                # Undo auto-save to isolate __exit__ behavior
                import json
                with open(books.DATA_FILE, "w") as f:
                    json.dump([asdict(b) for b in col2.books], f)
                raise RuntimeError("deliberate error")
        except RuntimeError:
            pass

        col4 = BookCollection()
        assert col4.find_book_by_title("Should Not Persist") is None

    def test_exception_is_not_suppressed(self):
        with pytest.raises(ValueError):
            with BookCollection() as col:
                raise ValueError("not suppressed")

    def test_returns_false_from_exit(self):
        col = BookCollection()
        result = col.__exit__(None, None, None)
        assert result is False

    def test_usable_as_context_manager_multiple_times(self):
        with BookCollection() as col:
            col.add_book("First", "Author", 2000)

        with BookCollection() as col2:
            col2.add_book("Second", "Author", 2001)

        col3 = BookCollection()
        assert col3.find_book_by_title("First") is not None
        assert col3.find_book_by_title("Second") is not None
