import sys
from books import BookCollection, validate_year
from utils import show_books


# Global collection instance
collection = BookCollection()


def handle_list():
    books = collection.list_books()
    show_books(books)


def handle_list_unread():
    books = collection.list_unread_books()
    if not books:
        print("\nNo unread books found.\n")
    else:
        show_books(books)


def handle_add():
    print("\nAdd a New Book\n")

    title = input("Title: ").strip()
    author = input("Author: ").strip()
    year_str = input("Year: ").strip()

    try:
        if not year_str:
            raise ValueError("Year is required.")
        year = int(year_str)
        validate_year(year)
        collection.add_book(title, author, year)
        print("\nBook added successfully.\n")
    except ValueError as e:
        print(f"\nError: {e}\n")


def handle_remove():
    print("\nRemove a Book\n")

    title = input("Enter the title of the book to remove: ").strip()
    if not title:
        print("\nTitle cannot be empty.\n")
        return

    if collection.remove_book(title):
        print(f"\n'{title}' has been removed from the collection.\n")
    else:
        print(f"\nNo book found with the title '{title}'.\n")


def handle_find():
    print("\nFind Books by Author\n")

    author = input("Author name: ").strip()
    books = collection.find_by_author(author)

    show_books(books)


def handle_rate():
    print("\nRate a Book\n")

    title = input("Enter the title of the book to rate: ").strip()
    rating_str = input("Rating (1-5): ").strip()

    try:
        rating = int(rating_str)
        if collection.rate_book(title, rating):
            print(f"\nRated \"{title}\" with {'★' * rating}{'☆' * (5 - rating)}.\n")
        else:
            print("\nBook not found.\n")
    except ValueError as e:
        print(f"\nError: {e}\n")


def handle_review():
    print("\nReview a Book\n")

    title = input("Enter the title of the book to review: ").strip()
    review = input("Your review: ").strip()

    try:
        if collection.review_book(title, review):
            print(f"\nReview added for \"{title}\".\n")
        else:
            print("\nBook not found.\n")
    except ValueError as e:
        print(f"\nError: {e}\n")


def handle_search():
    print("\nSearch Books by Year Range\n")

    start_str = input("Start year: ").strip()
    end_str = input("End year: ").strip()

    try:
        start = int(start_str)
        end = int(end_str)
        books = collection.list_by_year_range(start, end)
        show_books(books)
    except ValueError as e:
        print(f"\nError: {e}\n")


def show_help():
    print("""
Book Collection Helper

Commands:
  list         - Show all books
  list-unread  - Show unread books only
  add          - Add a new book
  remove       - Remove a book by title
  find         - Find books by author
  search       - Search books by year range
  rate         - Rate a book (1-5 stars)
  review       - Write a review for a book
  help         - Show this help message
""")


COMMANDS = {
    "list": handle_list,
    "list-unread": handle_list_unread,
    "add": handle_add,
    "remove": handle_remove,
    "find": handle_find,
    "search": handle_search,
    "rate": handle_rate,
    "review": handle_review,
    "help": show_help,
}


def main():
    if len(sys.argv) < 2:
        show_help()
        return

    command = sys.argv[1].lower()
    handler = COMMANDS.get(command)

    if handler:
        handler()
    else:
        print("Unknown command.\n")
        show_help()


if __name__ == "__main__":
    main()
