import random
import re
from datetime import datetime

from .database import (
    get_category_keywords,
    get_question_terms,
    get_random_answer,
    initialize_database,
)
from .math_solver import solve_math_prompt


_CATEGORY_ORDER = ("scss", "cpp", "javascript", "html", "css", "java", "python")


def _contains_keyword(text, keyword):
    if keyword[0].isalnum() and keyword[-1].isalnum():
        return re.search(r"(?<!\w)" + re.escape(keyword) + r"(?!\w)", text) is not None
    return keyword in text


def _explicit_category(text, category_keywords):
    for category in _CATEGORY_ORDER:
        if any(
            _contains_keyword(text, keyword)
            for keyword in category_keywords.get(category, ())
        ):
            return category
    return None


def _best_matches(text, question_terms, category=None):
    matches = [
        (len(trigger), term_category, answer_key)
        for term_category, trigger, answer_key in question_terms
        if (category is None or term_category == category)
        and _contains_keyword(text, trigger)
    ]
    if not matches:
        return []
    longest = max(length for length, _, _ in matches)
    return [
        (term_category, answer_key)
        for length, term_category, answer_key in matches
        if length == longest
    ]


def _choose_answer(category, answer_key):
    return get_random_answer(category, answer_key)


def respond_to_message(message):
    text = " ".join(message.lower().strip().split())
    initialize_database()

    if not text:
        return _choose_answer("basic", "fallback")

    math_answer = solve_math_prompt(text)
    if math_answer is not None:
        return math_answer

    if any(phrase in text for phrase in ("what time", "time is it", "current time")):
        return "The current time is " + datetime.now().strftime("%I:%M %p") + "."

    category_keywords = get_category_keywords()
    category = _explicit_category(text, category_keywords)
    question_terms = get_question_terms()

    if category is not None:
        matches = _best_matches(text, question_terms, category)
        answer_key = matches[0][1] if matches else "general"
        return _choose_answer(category, answer_key)

    matches = _best_matches(text, question_terms)
    if matches:
        best = set(matches)
        if len(best) == 1:
            category, answer_key = next(iter(best))
            return _choose_answer(category, answer_key)
        return "Which language do you mean: Python, HTML, CSS, JavaScript, SCSS, C++, or Java?"

    if any(_contains_keyword(text, keyword) for keyword in category_keywords.get("math", ())):
        return _choose_answer("math", "general")

    return random.choice([
        _choose_answer("basic", "fallback"),
        "Try asking about a specific programming topic or a math expression.",
        "I can help with Python, HTML, CSS, JavaScript, SCSS, C++, Java, and arithmetic.",
    ])
