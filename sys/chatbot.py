from modules.greeting import get_greeting, is_greeting
from modules.responses import respond_to_message


class Chatbot:
    def __init__(self, name="PyBot"):
        self.name = name

    def greeting(self):
        return get_greeting()

    def should_exit(self, message):
        return message.lower().strip().strip("!.,?") in {
            "bye",
            "goodbye",
            "exit",
            "quit",
        }

    def reply(self, message):
        if is_greeting(message):
            return get_greeting()
        return respond_to_message(message)
