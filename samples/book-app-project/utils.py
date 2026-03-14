from __future__ import annotations

from typing import TYPE_CHECKING

from datetime import datetime

from books import validate_year, MIN_YEAR

if TYPE_CHECKING:
    from books import Book


def print_menu() -> None:
    print("\n📚 Book Collection App")
    print("1. Add a book")
    print("2. List books")
    print("3. Mark book as read")
    print("4. Remove a book")
    print("5. Exit")


def get_user_choice() -> str:
    choice = input("Choose an option (1-5): ").strip()
    if not choice:
        print("No input provided. Please enter a number between 1 and 5.")
        return ""
    if not choice.isdigit():
        print(f"'{choice}' is not a valid number. Please enter a number between 1 and 5.")
        return ""
    return choice


def get_book_details() -> tuple[str, str, int] | None:
    """Prompt the user for book information via stdin.

    Collects title, author, and publication year interactively.
    Title and author are required; empty values cause an early exit.
    Year must be between 1450 and the current year.

    Returns:
        tuple[str, str, int]: A tuple of (title, author, year) on success.
        None: If the user provides an empty title, author, or invalid year.
    """
    title = input("Enter book title: ").strip()
    if not title:
        print("Title cannot be empty.")
        return None

    author = input("Enter author: ").strip()
    if not author:
        print("Author cannot be empty.")
        return None

    year_input = input("Enter publication year: ").strip()
    try:
        year = int(year_input)
        validate_year(year)
    except ValueError:
        max_year = datetime.now().year
        print(f"Invalid year. Year must be between {MIN_YEAR} and {max_year}.")
        return None

    return title, author, year


def show_books(books: list[Book]) -> None:
    """Display books in a user-friendly format."""
    if not books:
        print("No books found.")
        return

    print("\nYour Book Collection:\n")

    for index, book in enumerate(books, start=1):
        status = "✓" if book.read else " "
        stars = "★" * book.rating + "☆" * (5 - book.rating) if book.rating else "No rating"
        print(f"{index}. [{status}] {book.title} by {book.author} ({book.year}) {stars}")
        if book.review:
            print(f"      Review: \"{book.review}\"")

    print()
