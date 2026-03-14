import json
from dataclasses import dataclass, asdict
from datetime import datetime
from typing import List, Optional

DATA_FILE = "data.json"

MIN_YEAR = 1450


def validate_year(year: int) -> None:
    """Raise ValueError if year is outside the valid range (1450–current year)."""
    max_year = datetime.now().year
    if not isinstance(year, int) or isinstance(year, bool):
        raise ValueError(f"Year must be an integer between {MIN_YEAR} and {max_year}.")
    if year < MIN_YEAR or year > max_year:
        raise ValueError(f"Year must be between {MIN_YEAR} and {max_year}.")


@dataclass
class Book:
    """A single book entry in the collection.

    Attributes:
        title (str): The title of the book.
        author (str): The name of the book's author.
        year (int): The publication year.
        read (bool): Whether the book has been marked as read. Defaults to False.
        rating (Optional[int]): Star rating between 1 and 5, or None if unrated.
        review (Optional[str]): A text review, or None if no review has been written.

    Example:
        >>> book = Book(title="Dune", author="Frank Herbert", year=1965)
        >>> book.read
        False
        >>> book.rating is None
        True
    """
    title: str
    author: str
    year: int
    read: bool = False
    rating: Optional[int] = None
    review: Optional[str] = None


class BookCollection:
    """Manages a persistent collection of books backed by a JSON file.

    Books are loaded from ``data.json`` on initialisation and written back
    after every mutating operation.  If the file does not exist it is created
    automatically the first time books are saved.

    The class implements the context manager protocol so it can be used with
    a ``with`` statement.  On a clean exit the collection is saved to disk
    automatically; if an exception propagates out of the block the file is
    left unchanged.

    Attributes:
        books (List[Book]): The in-memory list of books in the collection.

    Example — standalone use::

        collection = BookCollection()
        collection.add_book("1984", "George Orwell", 1949)

    Example — context manager use::

        with BookCollection() as col:
            col.add_book("1984", "George Orwell", 1949)
            col.mark_as_read("1984")
        # collection is saved automatically on exit
    """

    def __init__(self) -> None:
        """Initialise an empty collection and load persisted books from disk."""
        self.books: List[Book] = []
        self.load_books()

    def __enter__(self) -> "BookCollection":
        """Enter the runtime context and return the collection instance.

        Returns:
            BookCollection: This instance, ready for use inside the ``with`` block.

        Example:
            >>> with BookCollection() as col:
            ...     col.add_book("Dune", "Frank Herbert", 1965)
        """
        return self

    def __exit__(self, exc_type: type | None, exc_val: BaseException | None, exc_tb: object | None) -> bool:
        """Exit the runtime context, saving the collection if no exception occurred.

        Args:
            exc_type: The exception class, or ``None`` on a clean exit.
            exc_val: The exception instance, or ``None`` on a clean exit.
            exc_tb: The traceback, or ``None`` on a clean exit.

        Returns:
            bool: Always ``False`` — exceptions are never suppressed.

        Example:
            >>> with BookCollection() as col:
            ...     col.add_book("Dune", "Frank Herbert", 1965)
            ... # save_books() is called here automatically
        """
        if exc_type is None:
            self.save_books()
        return False

    def load_books(self) -> None:
        """Load books from the JSON file into ``self.books``.

        Reads ``data.json`` from the current working directory and deserialises
        each entry into a :class:`Book` instance.  Two failure modes are handled
        gracefully:

        * **File not found** — the collection starts empty (normal first run).
        * **Corrupt JSON** — a warning is printed and the collection starts empty.

        Raises:
            No exceptions are raised; errors are handled internally.

        Example:
            >>> collection = BookCollection()   # load_books called automatically
            >>> isinstance(collection.books, list)
            True
        """
        try:
            with open(DATA_FILE, "r") as f:
                data = json.load(f)
                self.books = [Book(**b) for b in data]
        except FileNotFoundError:
            self.books = []
        except json.JSONDecodeError:
            print("Warning: data.json is corrupted. Starting with empty collection.")
            self.books = []

    def save_books(self) -> None:
        """Persist the current collection to ``data.json``.

        Serialises every :class:`Book` in ``self.books`` to a JSON array and
        writes it to ``data.json`` in the current working directory, creating
        or overwriting the file as needed.

        Raises:
            OSError: If the file cannot be written (e.g. permission denied or
                disk full).

        Example:
            >>> collection = BookCollection()
            >>> collection.add_book("Brave New World", "Aldous Huxley", 1932)
            Book(...)
            >>> # data.json now contains the updated list
        """
        with open(DATA_FILE, "w") as f:
            json.dump([asdict(b) for b in self.books], f, indent=2)

    def add_book(self, title: str, author: str, year: int) -> Book:
        """Add a new book to the collection and save it to disk.

        Args:
            title (str): The title of the book. Must be a non-empty, non-whitespace
                string.
            author (str): The name of the author.
            year (int): The publication year. Must be between 1450 and the
                current year (inclusive).

        Returns:
            Book: The newly created :class:`Book` instance that was added.

        Raises:
            ValueError: If ``title`` is empty or contains only whitespace,
                or if ``year`` is outside the range 1450–current year.

        Example:
            >>> collection = BookCollection()
            >>> book = collection.add_book("The Hobbit", "J.R.R. Tolkien", 1937)
            >>> book.title
            'The Hobbit'
            >>> book.read
            False
        """
        if not title or not title.strip():
            raise ValueError("Title cannot be empty.")
        validate_year(year)
        book = Book(title=title, author=author, year=year)
        self.books.append(book)
        self.save_books()
        return book

    def list_books(self) -> List[Book]:
        """Return all books in the collection.

        Returns:
            List[Book]: A list of every :class:`Book` currently in the
            collection.  The list is empty if no books have been added.

        Example:
            >>> collection = BookCollection()
            >>> collection.add_book("Dune", "Frank Herbert", 1965)
            Book(...)
            >>> len(collection.list_books())
            1
        """
        return self.books

    def list_unread_books(self) -> List[Book]:
        """Return only books that have not been marked as read.

        Returns:
            List[Book]: A list of every :class:`Book` in the collection
            whose ``read`` attribute is ``False``.  Returns an empty list
            if no unread books exist.

        Example:
            >>> collection = BookCollection()
            >>> collection.add_book("Dune", "Frank Herbert", 1965)
            Book(...)
            >>> len(collection.list_unread_books())
            1
            >>> collection.mark_as_read("Dune")
            True
            >>> collection.list_unread_books()
            []
        """
        return [b for b in self.books if not b.read]

    def list_by_year(self, start: int, end: int) -> List[Book]:
        """Return all books published between start and end year inclusive.

        Args:
            start: The earliest publication year to include.
            end: The latest publication year to include.

        Returns:
            A list of books with publication years between start and end.

        Raises:
            ValueError: If start is greater than end.
        """
        if start > end:
            raise ValueError(f"start ({start}) must not be greater than end ({end}).")
        return [b for b in self.books if start <= b.year <= end]

    def list_by_year_range(self, start: int, end: int) -> List[Book]:
        """Return all books published within the given year range (inclusive).

        Args:
            start: The earliest publication year to include.
            end: The latest publication year to include.

        Returns:
            A list of books with publication years between start and end.

        Raises:
            ValueError: If start is greater than end.
        """
        if start > end:
            raise ValueError(f"start ({start}) must not be greater than end ({end}).")
        return [b for b in self.books if start <= b.year <= end]

    def find_book_by_title(self, title: str) -> Optional[Book]:
        """Find a book by its title using a case-insensitive match.

        Args:
            title (str): The title to search for. Comparison is
                case-insensitive (e.g. ``"dune"`` matches ``"Dune"``).

        Returns:
            Optional[Book]: The matching :class:`Book` if found, or ``None``
            if no book with that title exists in the collection.

        Example:
            >>> collection = BookCollection()
            >>> collection.add_book("Dune", "Frank Herbert", 1965)
            Book(...)
            >>> collection.find_book_by_title("dune").author
            'Frank Herbert'
            >>> collection.find_book_by_title("Nonexistent") is None
            True
        """
        for book in self.books:
            if book.title.casefold() == title.casefold():
                return book
        return None

    def mark_as_read(self, title: str) -> bool:
        """Mark a book as read and save the updated collection to disk.

        Args:
            title (str): The title of the book to mark as read.
                Comparison is case-insensitive.

        Returns:
            bool: ``True`` if the book was found and updated, ``False`` if no
            book with the given title exists in the collection.

        Example:
            >>> collection = BookCollection()
            >>> collection.add_book("1984", "George Orwell", 1949)
            Book(...)
            >>> collection.mark_as_read("1984")
            True
            >>> collection.find_book_by_title("1984").read
            True
            >>> collection.mark_as_read("Nonexistent")
            False
        """
        book = self.find_book_by_title(title)
        if book:
            book.read = True
            self.save_books()
            return True
        return False

    def remove_book(self, title: str) -> bool:
        """Remove a book from the collection by title and save to disk.

        Uses an exact, case-insensitive match — ``"dune"`` removes ``"Dune"``
        but ``"Dun"`` or ``"Dune Messiah"`` are left untouched.

        Args:
            title (str): The title of the book to remove. Must be a non-empty,
                non-whitespace string. Comparison is case-insensitive.

        Returns:
            bool: ``True`` if the book was found and removed, ``False`` if no
            book with the given title exists in the collection.

        Raises:
            ValueError: If ``title`` is empty or contains only whitespace.

        Example:
            >>> collection = BookCollection()
            >>> collection.add_book("Fahrenheit 451", "Ray Bradbury", 1953)
            Book(...)
            >>> collection.remove_book("Fahrenheit 451")
            True
            >>> collection.find_book_by_title("Fahrenheit 451") is None
            True
            >>> collection.remove_book("Nonexistent")
            False
        """
        if not title or not title.strip():
            raise ValueError("Title cannot be empty.")
        book = self.find_book_by_title(title)
        if book:
            self.books.remove(book)
            self.save_books()
            return True
        return False

    def find_by_author(self, author: str) -> List[Book]:
        """Find all books by a given author using a case-insensitive partial match.

        Args:
            author (str): The author name (or partial name) to search for.
                Comparison is case-insensitive and supports substrings
                (e.g. ``"orwell"`` matches ``"George Orwell"``).

        Returns:
            List[Book]: A list of all :class:`Book` instances whose ``author``
            field contains ``author`` case-insensitively.  Returns an empty
            list if no matches are found.

        Example:
            >>> collection = BookCollection()
            >>> collection.add_book("1984", "George Orwell", 1949)
            Book(...)
            >>> collection.add_book("Animal Farm", "George Orwell", 1945)
            Book(...)
            >>> len(collection.find_by_author("orwell"))
            2
            >>> collection.find_by_author("Unknown Author")
            []
        """
        return [b for b in self.books if author.strip() and author.casefold() in b.author.casefold()]

    def rate_book(self, title: str, rating: int) -> bool:
        """Assign a star rating to a book and save to disk.

        Args:
            title (str): The title of the book to rate.
                Comparison is case-insensitive.
            rating (int): An integer star rating between 1 and 5 (inclusive).

        Returns:
            bool: ``True`` if the book was found and rated, ``False`` if no
            book with the given title exists in the collection.

        Raises:
            ValueError: If ``rating`` is not an integer or is outside the
                range 1–5.

        Example:
            >>> collection = BookCollection()
            >>> collection.add_book("Dune", "Frank Herbert", 1965)
            Book(...)
            >>> collection.rate_book("Dune", 5)
            True
            >>> collection.find_book_by_title("Dune").rating
            5
            >>> collection.rate_book("Dune", 6)
            Traceback (most recent call last):
                ...
            ValueError: Rating must be an integer between 1 and 5.
        """
        if not isinstance(rating, int) or rating < 1 or rating > 5:
            raise ValueError("Rating must be an integer between 1 and 5.")
        book = self.find_book_by_title(title)
        if book:
            book.rating = rating
            self.save_books()
            return True
        return False

    def review_book(self, title: str, review: str) -> bool:
        """Add or replace a text review on a book and save to disk.

        Leading and trailing whitespace is stripped from ``review`` before it
        is stored.

        Args:
            title (str): The title of the book to review.
                Comparison is case-insensitive.
            review (str): The review text. Must be a non-empty, non-whitespace
                string.

        Returns:
            bool: ``True`` if the book was found and the review was saved,
            ``False`` if no book with the given title exists in the collection.

        Raises:
            ValueError: If ``review`` is empty or contains only whitespace.

        Example:
            >>> collection = BookCollection()
            >>> collection.add_book("The Hobbit", "J.R.R. Tolkien", 1937)
            Book(...)
            >>> collection.review_book("The Hobbit", "A timeless adventure.")
            True
            >>> collection.find_book_by_title("The Hobbit").review
            'A timeless adventure.'
            >>> collection.review_book("The Hobbit", "   ")
            Traceback (most recent call last):
                ...
            ValueError: Review cannot be empty.
        """
        if not review or not review.strip():
            raise ValueError("Review cannot be empty.")
        book = self.find_book_by_title(title)
        if book:
            book.review = review.strip()
            self.save_books()
            return True
        return False
