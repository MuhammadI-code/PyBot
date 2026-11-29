from chatbot import Chatbot


def main():
    bot = Chatbot("PyBot")
    print(f"{bot.name}: {bot.greeting()}")

    while True:
        message = input("You: ").strip()
        if not message:
            continue

        if bot.should_exit(message):
            print(f"{bot.name}: Goodbye!")
            break

        print(f"{bot.name}: {bot.reply(message)}")


if __name__ == "__main__":
    main()
