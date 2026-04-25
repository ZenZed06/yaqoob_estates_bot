# test_console.py
# ─────────────────────────────────────────────
#  Run this file in PyCharm to test your bot
#  WITHOUT needing WhatsApp or Meta at all.
#  Just simulates a conversation in the terminal.
# ─────────────────────────────────────────────

from bot import bot_reply

def run_console_test():
    print("=" * 50)
    print("  ZEN ZED BOT — Console Test Mode")
    print("  Type your message. Type 'quit' to stop.")
    print("=" * 50)

    # Simulate a single test user
    test_phone = "923001234567"

    # Send an opening message to trigger the welcome
    opening = bot_reply(test_phone, "hi")
    print(f"\n🤖 Bot:\n{opening}\n")

    while True:
        user_input = input("👤 You: ").strip()

        if user_input.lower() == "quit":
            print("\n👋 Exiting console test. Bye!")
            break

        if not user_input:
            print("(empty message ignored)\n")
            continue

        reply = bot_reply(test_phone, user_input)
        print(f"\n🤖 Bot:\n{reply}\n")
        print("-" * 40)


if __name__ == "__main__":
    run_console_test()