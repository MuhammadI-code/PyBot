import json
import sqlite3
import threading
from functools import lru_cache
from pathlib import Path

from .answers import ANSWERS
from .questions import CATEGORIES, QUESTIONS


DATABASE_PATH = Path(__file__).with_name("chatbot.sqlite3")
MIN_QUESTION_ROWS = 80_000
MIN_ANSWER_ROWS = 40_000
_SEED_VERSION = "4"
_INITIALIZATION_LOCK = threading.Lock()
_INITIALIZED = False

_QUESTION_FORMS = (
    "what is {topic}",
    "what does {topic} mean",
    "explain {topic}",
    "how does {topic} work",
    "how do i use {topic}",
    "when should i use {topic}",
    "why is {topic} useful",
    "what should i know about {topic}",
    "show me an example of {topic}",
    "what mistakes should i avoid with {topic}",
)
_QUESTION_CONTEXTS = (
    "",
    " for beginners",
    " in simple terms",
    " in practice",
    " with an example",
    " step by step",
    " in a small project",
    " and common mistakes",
    " and when to use it",
    " with a code example",
    " compared with alternatives",
    " for a beginner project",
    " in modern development",
    " and its main uses",
    " and its limitations",
    " for someone new",
    " in a real project",
    " with accessibility in mind",
    " while debugging",
    " for production",
    " with a small example",
    " and common pitfalls",
    " compared with the older approach",
    " using current best practices",
    " for maintainable code",
    " with performance in mind",
    " and how to test it",
    " for a web application",
    " in a beginner project",
    " with security in mind",
    " and how to choose an approach",
)
_ANSWER_OPENINGS = (
    "",
    "Short answer: ",
    "In simple terms: ",
    "Key idea: ",
    "At a high level: ",
    "Practically speaking: ",
    "For a beginner: ",
    "Quick explanation: ",
    "The main point: ",
    "Useful detail: ",
    "Conceptually: ",
    "One useful way to think about it: ",
    "To summarize: ",
    "A concise answer: ",
    "In everyday use: ",
    "Remember: ",
)
_ANSWER_FOLLOW_UPS = (
    "",
    " Try a small example to make it concrete.",
    " A short test can help confirm the behavior.",
    " The best choice can depend on the project.",
    " Check version-specific documentation when needed.",
    " Start with the simplest working case.",
    " Practice by changing one thing at a time.",
    " Keep readability in mind.",
    " A small test can confirm the behavior.",
    " You can ask a follow-up with your code.",
    " This is a useful starting point.",
)


def _connect():
    connection = sqlite3.connect(str(DATABASE_PATH), timeout=30)
    connection.execute("PRAGMA foreign_keys = ON")
    return connection


def _question_rows():
    topics = [
        (category, keyword, answer_key)
        for category, question_map in QUESTIONS.items()
        for keyword, answer_key in question_map.items()
    ]
    if not topics:
        raise ValueError("No chatbot question topics are configured.")

    variants_per_topic, extra_topics = divmod(MIN_QUESTION_ROWS, len(topics))
    available_variants = len(_QUESTION_FORMS) * len(_QUESTION_CONTEXTS)
    if variants_per_topic + bool(extra_topics) > available_variants:
        raise ValueError("Not enough question templates to meet the configured database size.")

    rows = []
    for index, (category, keyword, answer_key) in enumerate(topics):
        desired_count = variants_per_topic + (index < extra_topics)
        topic_questions = [
            (form.format(topic=keyword) + context + "?")
            for form in _QUESTION_FORMS
            for context in _QUESTION_CONTEXTS
        ]
        rows.extend(
            (category, keyword, answer_key, question)
            for question in topic_questions[:desired_count]
        )

    if len(rows) < MIN_QUESTION_ROWS:
        raise ValueError("The generated question bank is smaller than the required minimum.")
    return rows


def _answer_rows():
    source_answers = [
        (category, answer_key, answer)
        for category, answer_map in ANSWERS.items()
        for answer_key, answer_list in answer_map.items()
        for answer in answer_list
    ]
    if not source_answers:
        raise ValueError("No chatbot answers are configured.")

    rows = [
        (category, answer_key, opening + answer + follow_up)
        for category, answer_key, answer in source_answers
        for opening in _ANSWER_OPENINGS
        for follow_up in _ANSWER_FOLLOW_UPS
    ]
    if len(rows) < MIN_ANSWER_ROWS:
        raise ValueError(
            "The curated answers and wording patterns do not produce the required {} answer rows.".format(
                MIN_ANSWER_ROWS
            )
        )
    return rows[:MIN_ANSWER_ROWS]


def _create_schema(connection):
    connection.executescript(
        """
        CREATE TABLE IF NOT EXISTS metadata (
            key TEXT PRIMARY KEY,
            value TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS categories (
            name TEXT PRIMARY KEY,
            keywords_json TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS topics (
            category TEXT NOT NULL,
            answer_key TEXT NOT NULL,
            PRIMARY KEY (category, answer_key),
            FOREIGN KEY (category) REFERENCES categories(name)
        );
        CREATE TABLE IF NOT EXISTS questions (
            id INTEGER PRIMARY KEY,
            category TEXT NOT NULL,
            trigger TEXT NOT NULL,
            answer_key TEXT NOT NULL,
            question_text TEXT NOT NULL,
            FOREIGN KEY (category, answer_key)
                REFERENCES topics(category, answer_key)
        );
        CREATE TABLE IF NOT EXISTS answers (
            id INTEGER PRIMARY KEY,
            category TEXT NOT NULL,
            answer_key TEXT NOT NULL,
            answer_text TEXT NOT NULL,
            FOREIGN KEY (category, answer_key)
                REFERENCES topics(category, answer_key)
        );
        CREATE INDEX IF NOT EXISTS question_trigger_index
            ON questions(category, trigger, answer_key);
        CREATE INDEX IF NOT EXISTS answer_topic_index
            ON answers(category, answer_key);
        """
    )


def _database_is_seeded(connection):
    row = connection.execute(
        "SELECT value FROM metadata WHERE key = 'seed_version'"
    ).fetchone()
    if row is None or row[0] != _SEED_VERSION:
        return False

    question_count = connection.execute("SELECT COUNT(*) FROM questions").fetchone()[0]
    answer_count = connection.execute("SELECT COUNT(*) FROM answers").fetchone()[0]
    return question_count >= MIN_QUESTION_ROWS and answer_count >= MIN_ANSWER_ROWS


def initialize_database(force=False):
    global _INITIALIZED

    with _INITIALIZATION_LOCK:
        if _INITIALIZED and not force:
            return

        DATABASE_PATH.parent.mkdir(parents=True, exist_ok=True)
        connection = _connect()
        try:
            _create_schema(connection)
            with connection:
                if force or not _database_is_seeded(connection):
                    connection.execute("DELETE FROM questions")
                    connection.execute("DELETE FROM answers")
                    connection.execute("DELETE FROM topics")
                    connection.execute("DELETE FROM categories")

                    connection.executemany(
                        "INSERT INTO categories(name, keywords_json) VALUES (?, ?)",
                        [
                            (name, json.dumps(keywords))
                            for name, keywords in CATEGORIES.items()
                        ],
                    )

                    topics = {
                        (category, answer_key)
                        for category, answer_map in ANSWERS.items()
                        for answer_key in answer_map
                    }
                    connection.executemany(
                        "INSERT INTO topics(category, answer_key) VALUES (?, ?)",
                        sorted(topics),
                    )
                    connection.executemany(
                        """
                        INSERT INTO questions(category, trigger, answer_key, question_text)
                        VALUES (?, ?, ?, ?)
                        """,
                        _question_rows(),
                    )
                    connection.executemany(
                        """
                        INSERT INTO answers(category, answer_key, answer_text)
                        VALUES (?, ?, ?)
                        """,
                        _answer_rows(),
                    )
                    connection.execute(
                        "INSERT OR REPLACE INTO metadata(key, value) VALUES ('seed_version', ?)",
                        (_SEED_VERSION,),
                    )
            _INITIALIZED = True
        finally:
            connection.close()

        get_category_keywords.cache_clear()
        get_question_terms.cache_clear()


def get_database_counts():
    initialize_database()
    connection = _connect()
    try:
        questions = connection.execute("SELECT COUNT(*) FROM questions").fetchone()[0]
        answers = connection.execute("SELECT COUNT(*) FROM answers").fetchone()[0]
        return questions, answers
    finally:
        connection.close()


@lru_cache(maxsize=1)
def get_category_keywords():
    initialize_database()
    connection = _connect()
    try:
        rows = connection.execute(
            "SELECT name, keywords_json FROM categories ORDER BY name"
        ).fetchall()
        return {name: tuple(json.loads(keywords)) for name, keywords in rows}
    finally:
        connection.close()


@lru_cache(maxsize=1)
def get_question_terms():
    initialize_database()
    connection = _connect()
    try:
        return tuple(
            connection.execute(
                """
                SELECT category, trigger, answer_key
                FROM questions
                GROUP BY category, trigger, answer_key
                ORDER BY length(trigger) DESC
                """
            ).fetchall()
        )
    finally:
        connection.close()


def get_random_answer(category, answer_key):
    initialize_database()
    connection = _connect()
    try:
        row = connection.execute(
            """
            SELECT answer_text FROM answers
            WHERE category = ? AND answer_key = ?
            ORDER BY RANDOM()
            LIMIT 1
            """,
            (category, answer_key),
        ).fetchone()
    finally:
        connection.close()

    if row is None:
        raise LookupError(
            "No answer is stored for category {!r} and topic {!r}.".format(
                category, answer_key
            )
        )
    return row[0]
