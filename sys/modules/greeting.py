import random


GREETINGS = ("hello", "hi", "hey", "good morning", "good evening")
GREETINGS_REPLY = (
    "Hello! How can I help you?",
    "Hi there! What would you like to talk about?",
    "Hey! I'm ready to chat.",
)


def is_greeting(message):
    words = message.lower().strip().strip("!.,?")
    return words in GREETINGS


def get_greeting():
    return random.choice(GREETINGS_REPLY)