import argparse

from modules.database import get_database_counts, initialize_database


def main():
    parser = argparse.ArgumentParser(description="Create or rebuild the chatbot SQLite database.")
    parser.add_argument(
        "--rebuild",
        action="store_true",
        help="Replace the existing question and answer records with the current source data.",
    )
    args = parser.parse_args()

    initialize_database(force=args.rebuild)
    question_count, answer_count = get_database_counts()
    print("Questions: {}".format(question_count))
    print("Answers: {}".format(answer_count))


if __name__ == "__main__":
    main()
