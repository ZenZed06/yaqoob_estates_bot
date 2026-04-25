import os
import requests
from flask import Flask, request, jsonify

app = Flask(__name__)

# ─────────────────────────────────────────────
#  CONFIG  — same credentials as your bot.py
# ─────────────────────────────────────────────
VERIFY_TOKEN    = "zenzed_bot_token"
ACCESS_TOKEN    = os.environ.get("ACCESS_TOKEN", "EAAVbZA5udWWQBRV0NEWNAz9XHoRQF2FZCrZCfKRD32JCguYHFkdqRhSriWTjo9zaUWy9Gl2ZCFpQX8zVIV3KP3w0NQU0q0prZA6mSOi2ECj8LK9ZB5v2ZCdGNwzGuxl4FKSR4e6Olg4Ohd7CcwDhM8KNCOdKf4JV6LfZBR2nl4oRPhNcO9VxULuVpdSeKZAbaaANerJUyT9l68yXeZCLenJs5joeeydZBAx6DSn099wl5DeU7H3lMZAFUtZB8aTQZAWvZCsQxvjDiVUu8zlqgg24ThkcbuErCYIwwZDZD")
PHONE_NUMBER_ID = os.environ.get("PHONE_NUMBER_ID", "1116693194858620")
AGENT_NUMBER    = "923218169596"

API_URL = f"https://graph.facebook.com/v19.0/{PHONE_NUMBER_ID}/messages"
HEADERS = {
    "Authorization": f"Bearer {ACCESS_TOKEN}",
    "Content-Type":  "application/json",
}

# ─────────────────────────────────────────────
#  SESSION STATE  (in-memory; resets on restart)
#  Tracks where each user is in the conversation
# ─────────────────────────────────────────────
user_state = {}   # { "923001234567": "state_name" }

STATE_NONE          = "none"
STATE_AWAITING_PROC = "awaiting_proceed"   # waiting for Yes/No on welcome
STATE_MAIN_MENU     = "main_menu"
STATE_AGENT_QUERY   = "agent_query"        # waiting for user's free-text query


# ─────────────────────────────────────────────────────────────────────────────
#  HELPER — send any payload to the API
# ─────────────────────────────────────────────────────────────────────────────
def send(payload: dict):
    resp = requests.post(API_URL, headers=HEADERS, json=payload)
    if not resp.ok:
        print(f"[META ERROR] {resp.status_code}: {resp.text}")
    return resp


# ─────────────────────────────────────────────────────────────────────────────
#  HELPER — send a plain text message
# ─────────────────────────────────────────────────────────────────────────────
def send_text(to: str, text: str):
    return send({
        "messaging_product": "whatsapp",
        "to": to,
        "type": "text",
        "text": {"preview_url": False, "body": text},
    })


# ─────────────────────────────────────────────────────────────────────────────
#  HELPER — send interactive BUTTON message  (max 3 buttons)
# ─────────────────────────────────────────────────────────────────────────────
def send_buttons(to: str, body: str, buttons: list, header: str = None, footer: str = None):
    """
    buttons = [{"id": "btn_id", "title": "Button Label"}, ...]
    """
    interactive = {
        "type": "button",
        "body": {"text": body},
        "action": {
            "buttons": [
                {"type": "reply", "reply": {"id": b["id"], "title": b["title"]}}
                for b in buttons
            ]
        },
    }
    if header:
        interactive["header"] = {"type": "text", "text": header}
    if footer:
        interactive["footer"] = {"text": footer}

    return send({
        "messaging_product": "whatsapp",
        "to": to,
        "type": "interactive",
        "interactive": interactive,
    })


# ─────────────────────────────────────────────────────────────────────────────
#  HELPER — send interactive LIST message  (up to 10 rows)
# ─────────────────────────────────────────────────────────────────────────────
def send_list(to: str, body: str, button_label: str, sections: list,
              header: str = None, footer: str = None):
    """
    sections = [
        {
            "title": "Section Title",
            "rows": [{"id": "row_id", "title": "Row Title", "description": "optional"}, ...]
        }
    ]
    """
    interactive = {
        "type": "list",
        "body": {"text": body},
        "action": {
            "button": button_label,
            "sections": sections,
        },
    }
    if header:
        interactive["header"] = {"type": "text", "text": header}
    if footer:
        interactive["footer"] = {"text": footer}

    return send({
        "messaging_product": "whatsapp",
        "to": to,
        "type": "interactive",
        "interactive": interactive,
    })


# ─────────────────────────────────────────────────────────────────────────────
#  FLOWS — each function sends the right message for a given step
# ─────────────────────────────────────────────────────────────────────────────

def send_welcome(to: str):
    """Step 1 — Welcome message with Proceed / Decline buttons."""
    body = (
        "🏡 *Welcome to Yaqoob Estates*\n"
        "_The Sign of Experience, Since 1974_\n\n"
        "For over five decades, Yaqoob Estates has been a trusted name in real estate "
        "across Pakistan and beyond. Whether you are looking to buy, sell, rent, or invest — "
        "we are here to guide you every step of the way.\n\n"
        "Our WhatsApp assistant is available *24/7* to answer your queries instantly.\n\n"
        "📌 _Yaqoob Estates will never ask for any personal or financial passwords. "
        "Please do not share sensitive information with anyone._\n\n"
        "Tap *Proceed* to get started. 👇"
    )
    send_buttons(
        to=to,
        header="🏢 Yaqoob Estates",
        body=body,
        buttons=[
            {"id": "btn_proceed", "title": "✅ Proceed"},
            {"id": "btn_decline", "title": "❌ Decline"},
        ],
        footer="Est. 1974 · Lahore · Islamabad · Dubai",
    )
    user_state[to] = STATE_AWAITING_PROC


def send_main_menu(to: str):
    """Step 2 — Main menu as a List message."""
    send_list(
        to=to,
        header="🏡 Yaqoob Estates — Main Menu",
        body="How can we assist you today?\n\nPlease select an option from the menu below 👇",
        button_label="📋 View Options",
        sections=[
            {
                "title": "Our Services",
                "rows": [
                    {"id": "menu_about",    "title": "🏢 About Us",          "description": "Learn about Yaqoob Estates"},
                    {"id": "menu_services", "title": "🛎️ Our Services",       "description": "What we offer"},
                    {"id": "menu_areas",    "title": "📍 Areas We Cover",     "description": "Cities & societies we operate in"},
                    {"id": "menu_location", "title": "🗺️ Office Location",    "description": "Visit us in Palm City Lahore"},
                    {"id": "menu_agent",    "title": "🤝 Talk to Agent",      "description": "Send your query to our agent"},
                ],
            }
        ],
        footer="Select any option to continue",
    )
    user_state[to] = STATE_MAIN_MENU


def send_about(to: str):
    """Option 1 — About Yaqoob Estates."""
    text = (
        "🏢 *About Yaqoob Estates*\n"
        "━━━━━━━━━━━━━━━━━━━━━━\n\n"
        "Founded in *1974*, Yaqoob Estates has grown to become one of the most respected "
        "and experienced real estate agencies in Pakistan. What started as a vision of "
        "providing honest, reliable, and professional property services has today evolved "
        "into a legacy built on trust, integrity, and results.\n\n"
        "🌟 *Led by Mr. Zahid Yaqoob*, who inherited and continued the excellence of his "
        "father's work, the business has served thousands of satisfied clients across "
        "residential, commercial, and investment property sectors.\n\n"
        "For over *50 years*, our clients have chosen us because of:\n"
        "✔️ Decades of market knowledge & expertise\n"
        "✔️ A strong network across Pakistan & internationally\n"
        "✔️ Transparent dealings with no hidden surprises\n"
        "✔️ Personalised service tailored to every client's needs\n"
        "✔️ A proven track record families have trusted for generations\n\n"
        "💬 _\"Real estate is not just about property — it's about finding the right place "
        "for the right people at the right time.\"_\n\n"
        "— *Yaqoob Estates, Since 1974* 🏡"
    )
    send_text(to, text)
    send_back_or_menu(to)


def send_services(to: str):
    """Option 2 — Our Services."""
    text = (
        "🛎️ *Our Services*\n"
        "━━━━━━━━━━━━━━━━━━━━━━\n\n"
        "At Yaqoob Estates, we offer a *comprehensive range of real estate services* "
        "to meet every need:\n\n"
        "🏠 *Residential Sales* — Houses, villas & bungalows for sale\n"
        "🏢 *Commercial Properties* — Offices, shops & commercial plots\n"
        "🏗️ *Plots* — Residential & commercial plots in prime locations\n"
        "🏘️ *Rental Properties* — Houses, apartments & shops for rent\n"
        "🏙️ *Apartments* — Modern apartments for sale & rent\n"
        "📦 *Installment Plans* — Easy instalment-based property deals\n"
        "🌍 *Overseas Investment* — Properties in Dubai & international markets\n"
        "📊 *Property Investment Advisory* — Expert guidance for investors\n\n"
        "Whether you are a *first-time buyer*, a *seasoned investor*, or looking to "
        "*rent the perfect home* — we have you covered.\n\n"
        "📞 *For personalised assistance, contact:*\n"
        "*Zahid Yaqoob* — 0321-8169596\n\n"
        "_Have a specific query? Use 'Talk to Agent' from the main menu and we'll "
        "get back to you shortly!_ 👇"
    )
    send_text(to, text)
    send_back_or_menu(to)


def send_areas(to: str):
    """Option 3 — Areas We Cover."""
    text = (
        "📍 *Areas We Cover*\n"
        "━━━━━━━━━━━━━━━━━━━━━━\n\n"
        "Yaqoob Estates operates across *Pakistan and internationally*, "
        "covering the following prime locations:\n\n"
        "🇦🇪 *DUBAI*\n"
        "   • International real estate investment opportunities\n\n"
        "🏙️ *ISLAMABAD*\n"
        "   • Prime residential & commercial properties\n\n"
        "🏘️ *LAHORE*\n"
        "   • *DHA (Defence Housing Authority)*\n"
        "   • *Palm City*\n"
        "   • *Bahria Town*\n"
        "   • *Shah Alam Market*\n"
        "   • *Azam Market*\n"
        "   • *Lahore Sky*\n\n"
        "📌 _Our deep roots in Lahore's DHA and surrounding societies mean we have "
        "unmatched knowledge of local property values, trends, and opportunities._\n\n"
        "Looking for a property in a specific area? Tap *Talk to Agent* and tell us "
        "your requirements — we'll find the best options for you. 🏡"
    )
    send_text(to, text)
    send_back_or_menu(to)


def send_location(to: str):
    """Option 4 — Office Location."""
    text = (
        "🗺️ *Our Office Location*\n"
        "━━━━━━━━━━━━━━━━━━━━━━\n\n"
        "📌 *Yaqoob Estates*\n"
        "Palm City, 27-A commercial,\n"
        "Main boulevard, Main Lahore – Kasur Rd, Lahore, Pakistan\n\n"
        "🔗 *Google Maps:*\n"
        "https://maps.app.goo.gl/RFfLGpEiqPqGKxkJA\n\n"
        "🕘 *Office Hours:*\n"
        "Monday – Saturday: 10:00 AM – 7:00 PM\n"
        "Sunday: By appointment only\n\n"
        "📞 *Contact:* 0321-8169596\n\n"
        "_We welcome walk-ins! Our team is always ready to assist you in person._ 🤝"
    )
    send_text(to, text)
    send_back_or_menu(to)


def send_agent_prompt(to: str):
    """Option 5 — Talk to Agent: ask the user to type their query."""
    text = (
        "🤝 *Talk to Our Agent*\n"
        "━━━━━━━━━━━━━━━━━━━━━━\n\n"
        "You are now connected to our agent service. Please type your query in *detail* "
        "including the following information so we can assist you better:\n\n"
        "📋 *Please mention:*\n"
        "• 📍 Preferred area / society / city\n"
        "• 🏠 Property type (house, plot, apartment, shop, etc.)\n"
        "• 💰 Your budget\n"
        "• 🔑 Purpose (buy / sell / rent / invest)\n"
        "• 📞 Your contact number (if different from this one)\n"
        "• 📝 Any other requirements or questions\n\n"
        "Simply type your message below and our agent *Zahid Yaqoob* will contact you shortly! 👇"
    )
    send_text(to, text)
    user_state[to] = STATE_AGENT_QUERY


def forward_to_agent(from_number: str, query: str):
    """Forward user's query to the agent number."""
    msg = (
        f"📩 *New Client Query — Yaqoob Estates Bot*\n"
        f"━━━━━━━━━━━━━━━━━━━━━━\n\n"
        f"👤 *From:* +{from_number}\n\n"
        f"💬 *Message:*\n{query}"
    )
    send_text(AGENT_NUMBER, msg)


def send_query_confirmation(to: str):
    """Confirm to user that their query was forwarded."""
    text = (
        "✅ *Query Received!*\n\n"
        "Thank you for reaching out to *Yaqoob Estates*.\n\n"
        "Your message has been forwarded to *Zahid Yaqoob* and they will contact you shortly. "
        "Please ensure your WhatsApp is active so we can reach you.\n\n"
        "🕘 _Our team typically responds within a few hours during business hours "
        "(Mon–Sat, 10 AM – 7 PM)._\n\n"
        "Is there anything else we can help you with?"
    )
    send_buttons(
        to=to,
        body=text,
        buttons=[
            {"id": "btn_main_menu", "title": "🏠 Main Menu"},
            {"id": "btn_new_query", "title": "📩 New Query"},
        ],
    )
    user_state[to] = STATE_MAIN_MENU


def send_back_or_menu(to: str):
    """Reusable 'Back to Main Menu' button shown after every info section."""
    send_buttons(
        to=to,
        body="What would you like to do next?",
        buttons=[
            {"id": "btn_main_menu", "title": "🏠 Main Menu"},
            {"id": "btn_agent",     "title": "🤝 Talk to Agent"},
        ],
        footer="Yaqoob Estates · Est. 1974",
    )


def send_decline_msg(to: str):
    """Shown when user taps Decline on welcome."""
    text = (
        "👋 No problem at all!\n\n"
        "Whenever you are ready to explore properties or have any real estate queries, "
        "feel free to message us again.\n\n"
        "*Yaqoob Estates* is always here for you. 🏡\n"
        "_The Sign of Experience, Since 1974_"
    )
    send_text(to, text)
    user_state[to] = STATE_NONE


def send_unknown_msg(to: str):
    """Fallback for anything the bot doesn't understand."""
    send_buttons(
        to=to,
        body=(
            "🤔 Sorry, I didn't quite understand that.\n\n"
            "Please use the buttons provided to navigate, or tap *Main Menu* "
            "to see all available options."
        ),
        buttons=[
            {"id": "btn_main_menu",  "title": "🏠 Main Menu"},
            {"id": "btn_agent",      "title": "🤝 Talk to Agent"},
        ],
        footer="Use the buttons to navigate",
    )


# ─────────────────────────────────────────────────────────────────────────────
#  CORE ROUTER — decides what to do with each incoming message
# ─────────────────────────────────────────────────────────────────────────────

def handle_message(from_number: str, msg_type: str, msg_body: str, interactive_id: str):
    state = user_state.get(from_number, STATE_NONE)

    # ── Interactive button / list replies ──────────────────────────────────
    if msg_type == "interactive" and interactive_id:
        iid = interactive_id.lower()

        # Welcome screen
        if iid == "btn_proceed":
            send_main_menu(from_number)
            return
        if iid == "btn_decline":
            send_decline_msg(from_number)
            return

        # Main menu options
        if iid == "menu_about":
            send_about(from_number)
            return
        if iid == "menu_services":
            send_services(from_number)
            return
        if iid == "menu_areas":
            send_areas(from_number)
            return
        if iid == "menu_location":
            send_location(from_number)
            return
        if iid in ("menu_agent", "btn_agent"):
            send_agent_prompt(from_number)
            return

        # Navigation buttons
        if iid == "btn_main_menu":
            send_main_menu(from_number)
            return
        if iid == "btn_new_query":
            send_agent_prompt(from_number)
            return

    # ── Free text handling ─────────────────────────────────────────────────
    if msg_type == "text":
        text = msg_body.strip().lower()

        # User is in the agent query flow — forward whatever they type
        if state == STATE_AGENT_QUERY:
            forward_to_agent(from_number, msg_body.strip())
            send_query_confirmation(from_number)
            return

        # Common keywords — always honour regardless of state
        if text in ("hi", "hello", "hey", "salam", "assalam", "start", "menu"):
            send_welcome(from_number)
            return

        if text in ("main menu", "back", "home"):
            send_main_menu(from_number)
            return

        # First-time or reset user — send welcome
        if state == STATE_NONE:
            send_welcome(from_number)
            return

        # User is on the welcome/proceed screen but typed instead of tapping
        if state == STATE_AWAITING_PROC:
            if text in ("yes", "proceed", "ok", "okay", "sure"):
                send_main_menu(from_number)
            elif text in ("no", "decline", "cancel", "nahi", "nope"):
                send_decline_msg(from_number)
            else:
                send_buttons(
                    to=from_number,
                    body=(
                        "Please tap one of the buttons below to proceed. 👇\n\n"
                        "_(Tap ✅ Proceed to explore our services, or ❌ Decline to exit.)_"
                    ),
                    buttons=[
                        {"id": "btn_proceed", "title": "✅ Proceed"},
                        {"id": "btn_decline", "title": "❌ Decline"},
                    ],
                )
            return

        # User is on main menu but typed something random
        if state == STATE_MAIN_MENU:
            send_unknown_msg(from_number)
            return

    # ── Unsupported message type (image, audio, video, sticker, etc.) ──────
    send_buttons(
        to=from_number,
        body=(
            "👋 Hello! Thank you for reaching out to *Yaqoob Estates*.\n\n"
            "I can only process text and button replies at the moment. "
            "Please use the menu below to get started. 👇"
        ),
        buttons=[
            {"id": "btn_proceed", "title": "🏠 Get Started"},
            {"id": "btn_agent",   "title": "🤝 Talk to Agent"},
        ],
        footer="The Sign of Experience, Since 1974",
    )


# ─────────────────────────────────────────────────────────────────────────────
#  WEBHOOK
# ─────────────────────────────────────────────────────────────────────────────

@app.route("/webhook", methods=["GET"])
def verify():
    if request.args.get("hub.verify_token") == VERIFY_TOKEN:
        return request.args.get("hub.challenge", ""), 200
    return "Forbidden", 403


@app.route("/webhook", methods=["POST"])
def webhook():
    data = request.get_json(silent=True)
    if not data:
        return jsonify({"status": "no data"}), 200

    try:
        for entry in data.get("entry", []):
            for change in entry.get("changes", []):
                value = change.get("value", {})

                # Ignore status updates (delivered, read receipts)
                if "statuses" in value and "messages" not in value:
                    continue

                messages = value.get("messages", [])
                for message in messages:
                    from_number = message.get("from", "")
                    msg_type    = message.get("type", "")

                    msg_body       = ""
                    interactive_id = ""

                    if msg_type == "text":
                        msg_body = message.get("text", {}).get("body", "")

                    elif msg_type == "interactive":
                        inter = message.get("interactive", {})
                        inter_type = inter.get("type", "")
                        if inter_type == "button_reply":
                            interactive_id = inter.get("button_reply", {}).get("id", "")
                            msg_body       = inter.get("button_reply", {}).get("title", "")
                        elif inter_type == "list_reply":
                            interactive_id = inter.get("list_reply", {}).get("id", "")
                            msg_body       = inter.get("list_reply", {}).get("title", "")

                    if from_number:
                        handle_message(from_number, msg_type, msg_body, interactive_id)

    except Exception as e:
        print(f"[WEBHOOK ERROR] {e}")

    return jsonify({"status": "ok"}), 200


# ─────────────────────────────────────────────────────────────────────────────
#  ENTRY POINT
# ─────────────────────────────────────────────────────────────────────────────
if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    print(f"🏡 Yaqoob Estates Bot running on port {port}")
    app.run(host="0.0.0.0", port=port, debug=True)