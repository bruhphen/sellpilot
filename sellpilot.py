#!/usr/bin/env python3
"""SellPilot — a 24/7 sales-DM assistant that runs on your own computer.

What it does
------------
Reads customer messages (from a JSON inbox file you export or paste),
understands what each customer is asking (price, delivery, discount,
order, payment, stock, complaint, greeting), finds the matching product
in your catalog, and drafts a ready-to-send reply in English or Hinglish.
It also scores every lead (hot / warm / cold) and builds a follow-up
queue so no interested customer is forgotten at 3 AM.

What it does NOT do (honest limits)
-----------------------------------
- It does not log in to Instagram, WhatsApp, or any other app.
- It never sends a message by itself. Every reply is a *draft* that you
  review and send. That is deliberate: auto-DM tools get accounts banned.
- It uses no AI API and needs no API key. Intent detection is keyword
  based, so it works offline and costs Rs 0 — but it only understands
  the patterns listed in INTENT_PATTERNS below. Add your own words there.

Usage
-----
    python3 sellpilot.py demo
    python3 sellpilot.py reply "Bhaiya is kurti ka price kya hai?"
    python3 sellpilot.py process examples/inbox.json --catalog examples/catalog.json
    python3 sellpilot.py process examples/inbox.json --out drafts.json

Python 3.8+, standard library only. MIT licence.
"""

import argparse
import json
import re
import sys
from datetime import datetime, timedelta

# ---------------------------------------------------------------------------
# Intent detection: keyword patterns in English + Hinglish.
# Add your customers' own words here — that is how SellPilot "learns" your shop.
# ---------------------------------------------------------------------------
INTENT_PATTERNS = {
    "complaint": [
        "refund", "kharab", "damage", "broken", "wrong", "galat", "problem",
        "complaint", "return karna", "pasand nahi", "quality bakwas",
    ],
    "order": [
        "order", "buy", "lena hai", "leni hai", "book kar", "book karo",
        "chahiye", "bhej do", "send kar do", "confirm",
    ],
    "payment": [
        "payment", "pay kaise", "upi", "cod", "cash on delivery",
        "advance", "gpay", "phonepe", "paytm",
    ],
    "discount": [
        "discount", "offer", "kam karo", "kam kar do", "sasta", "less",
        "best price", "final price", "last price", "rate kam",
    ],
    "price": [
        "price", "kitna", "kitne", "rate", "cost", "₹", "rs.", "rupees",
        "paisa", "daam",
    ],
    "delivery": [
        "delivery", "deliver", "kab milega", "kab tak", "shipping",
        "ship", "courier", "pahunchega", "dispatch",
    ],
    "stock": [
        "available", "hai kya", "stock", "milega kya", "in stock",
        "size hai", "colour hai", "color hai",
    ],
    "greeting": [
        "hi", "hii", "hello", "hey", "namaste", "assalam", "good morning",
        "good evening",
    ],
}

# Priority when several intents match: a complaint must never get a sales pitch.
INTENT_PRIORITY = [
    "complaint", "order", "payment", "discount", "price", "delivery",
    "stock", "greeting",
]

HINGLISH_MARKERS = [
    "kya", "hai", "kitna", "kitne", "bhaiya", "bhai", "chahiye", "milega",
    "karo", "kar do", "bhej", "lena", "leni", "kab", "kaise", "nahi",
    "aap", "mera", "mujhe", "hogi", "batao", "karna", "wala", "wali",
    "nikla", "milegi",
]

LEAD_SCORE = {
    "order": 90, "payment": 85, "price": 70, "discount": 65,
    "delivery": 60, "stock": 55, "complaint": 40, "greeting": 20,
    "unknown": 30,
}


def detect_language(text):
    """Return 'hinglish' if the message looks like Hinglish, else 'english'."""
    lowered = text.lower()
    hits = sum(1 for word in HINGLISH_MARKERS if re.search(r"\b" + re.escape(word) + r"\b", lowered))
    return "hinglish" if hits >= 2 else "english"


def detect_intent(text):
    """Return (intent, matched_keyword). Falls back to 'unknown'."""
    lowered = text.lower()
    for intent in INTENT_PRIORITY:
        for keyword in INTENT_PATTERNS[intent]:
            if keyword in lowered:
                return intent, keyword
    return "unknown", None


def find_product(text, catalog):
    """Find the catalog product mentioned in the message, if any."""
    lowered = text.lower()
    best = None
    for product in catalog:
        for name in [product["name"]] + product.get("aliases", []):
            if name.lower() in lowered:
                if best is None or len(name) > len(best[1]):
                    best = (product, name)
    return best[0] if best else None


def money(amount):
    return "₹{:,}".format(amount)


# ---------------------------------------------------------------------------
# Reply templates. {product}, {price}, {delivery_days}, {shop} are filled in.
# Edit these to sound like you — that is the whole point.
# ---------------------------------------------------------------------------
TEMPLATES = {
    "english": {
        "greeting": "Hi! Welcome to {shop} 🙌 Tell me which product you liked and I will share full details.",
        "price": "Hi! {product} is {price}. Delivery takes {delivery_days} days. Want me to book one for you?",
        "price_no_product": "Hi! Which product's price do you want? Send me a screenshot or the name and I will tell you right away.",
        "discount": "Hi! {product} is already at its best price {price} 🙏 If you order today I can do free delivery. Shall I book it?",
        "delivery": "Hi! We deliver in {delivery_days} days, all over India. COD is available. Want to order {product}?",
        "stock": "Yes, {product} is in stock right now ✅ Price is {price}. Shall I reserve one for you?",
        "order": "Great choice! {product} ({price}) — please share your name, full address and phone number, and I will confirm your order right away.",
        "payment": "You can pay by UPI, or choose Cash on Delivery and pay when it arrives. Which do you prefer for {product}?",
        "complaint": "I am really sorry about this 🙏 Please share your order number and a photo of the issue — I will fix it today itself.",
        "unknown": "Hi! Thanks for messaging {shop} 🙌 Could you tell me a little more — which product are you asking about?",
    },
    "hinglish": {
        "greeting": "Hi! {shop} me welcome hai 🙌 Kaunsa product pasand aaya, batao — main poori detail bhej deta hu.",
        "price": "Hi! {product} ka price {price} hai. Delivery {delivery_days} din me ho jati hai. Ek book kar du aapke liye?",
        "price_no_product": "Hi! Kis product ka price chahiye? Screenshot ya naam bhej do, main abhi bata deta hu.",
        "discount": "Hi! {product} pehle se best price {price} par hai 🙏 Aaj order karo to delivery free kar dunga. Book kar du?",
        "delivery": "Hi! Delivery {delivery_days} din me ho jati hai, poore India me. COD bhi available hai. {product} order karna hai?",
        "stock": "Ha, {product} abhi stock me hai ✅ Price {price} hai. Ek reserve kar du aapke liye?",
        "order": "Bahut badhiya choice! {product} ({price}) — bas apna naam, poora address aur phone number bhej do, main abhi order confirm kar deta hu.",
        "payment": "Payment UPI se kar sakte ho, ya Cash on Delivery me product milne par. {product} ke liye kaunsa theek rahega?",
        "complaint": "Iske liye dil se sorry 🙏 Apna order number aur photo bhej do — main aaj hi solve kar deta hu.",
        "unknown": "Hi! {shop} ko message karne ke liye thanks 🙌 Thoda aur batao — kis product ke baare me puchh rahe ho?",
    },
}


def draft_reply(message, catalog, shop="our shop"):
    """Draft one reply. Returns a dict; nothing is ever sent automatically."""
    text = message.get("text", "")
    intent, keyword = detect_intent(text)
    language = detect_language(text)
    product = find_product(text, catalog)

    template_key = intent
    if intent == "price" and product is None:
        template_key = "price_no_product"

    template = TEMPLATES[language][template_key]
    reply = template.format(
        shop=shop,
        product=product["name"] if product else "this product",
        price=money(product["price"]) if product else "—",
        delivery_days=product.get("delivery_days", 4) if product else 4,
    )

    score = LEAD_SCORE[intent]
    if product is not None and intent in ("price", "discount", "delivery", "stock"):
        score += 10  # asked about a specific product = warmer lead
    lead = "hot" if score >= 80 else "warm" if score >= 50 else "cold"

    return {
        "customer": message.get("customer", "unknown"),
        "message": text,
        "intent": intent,
        "matched_keyword": keyword,
        "language": language,
        "product": product["name"] if product else None,
        "lead_score": score,
        "lead": lead,
        "draft_reply": reply,
        "status": "draft — review and send yourself, SellPilot never auto-sends",
    }


def follow_up_queue(drafts, hours=24):
    """Hot/warm leads get a follow-up if they go silent."""
    when = (datetime.now() + timedelta(hours=hours)).strftime("%Y-%m-%d %H:%M")
    queue = []
    for draft in drafts:
        if draft["lead"] in ("hot", "warm") and draft["intent"] != "complaint":
            queue.append({
                "customer": draft["customer"],
                "lead": draft["lead"],
                "follow_up_at": when,
                "suggested_message": (
                    "Hi! Kal aapne {} ke baare me puchha tha — koi doubt ho to "
                    "batao, main help kar deta hu 🙌".format(draft["product"] or "product")
                ),
            })
    return queue


def process_inbox(messages, catalog, shop="our shop"):
    drafts = [draft_reply(m, catalog, shop=shop) for m in messages]
    drafts.sort(key=lambda d: d["lead_score"], reverse=True)  # hottest first
    return {"drafts": drafts, "follow_ups": follow_up_queue(drafts)}


DEMO_CATALOG = [
    {"name": "Cotton Kurti", "aliases": ["kurti"], "price": 799, "delivery_days": 4},
    {"name": "Wireless Earbuds", "aliases": ["earbuds", "buds"], "price": 1299, "delivery_days": 3},
    {"name": "Steel Bottle 1L", "aliases": ["bottle"], "price": 449, "delivery_days": 5},
]

DEMO_INBOX = [
    {"customer": "priya.sharma", "text": "Hi bhaiya, is kurti ka price kya hai?"},
    {"customer": "rohit_k", "text": "Earbuds order karna hai, COD available hai kya?"},
    {"customer": "sneha.m", "text": "Bottle ka rate kam karo, discount milega?"},
    {"customer": "amit.v", "text": "Delivery kab tak hogi?"},
    {"customer": "kavita.r", "text": "Product kharab nikla, refund chahiye"},
    {"customer": "new_visitor", "text": "Hello"},
]


def print_report(result):
    print("\n=== DRAFT REPLIES (hottest lead first) — review before sending ===")
    for d in result["drafts"]:
        print("\n[{} | {} | score {}] {}: {!r}".format(
            d["lead"].upper(), d["intent"], d["lead_score"], d["customer"], d["message"]))
        print("  -> " + d["draft_reply"])
    if result["follow_ups"]:
        print("\n=== FOLLOW-UP QUEUE (if they go silent) ===")
        for f in result["follow_ups"]:
            print("- {} ({}) at {}: {}".format(
                f["customer"], f["lead"], f["follow_up_at"], f["suggested_message"]))


def main(argv=None):
    parser = argparse.ArgumentParser(description="SellPilot — 24/7 sales-DM draft assistant (never auto-sends)")
    parser.add_argument("--shop", default="our shop", help="your shop name used in replies")
    sub = parser.add_subparsers(dest="command")

    sub.add_parser("demo", help="run the built-in demo inbox")

    reply_parser = sub.add_parser("reply", help="draft a reply to one message")
    reply_parser.add_argument("text", help="the customer message, in quotes")
    reply_parser.add_argument("--catalog", help="catalog JSON file (default: demo catalog)")

    process_parser = sub.add_parser("process", help="process an inbox JSON file")
    process_parser.add_argument("inbox", help="inbox JSON: [{customer, text}, ...]")
    process_parser.add_argument("--catalog", help="catalog JSON file (default: demo catalog)")
    process_parser.add_argument("--out", help="also write drafts+follow-ups to this JSON file")

    args = parser.parse_args(argv)

    def load_catalog(path):
        if not path:
            return DEMO_CATALOG
        with open(path, encoding="utf-8") as fh:
            return json.load(fh)

    if args.command == "demo" or args.command is None:
        print_report(process_inbox(DEMO_INBOX, DEMO_CATALOG, shop=args.shop))
    elif args.command == "reply":
        result = process_inbox(
            [{"customer": "customer", "text": args.text}],
            load_catalog(args.catalog), shop=args.shop)
        print_report(result)
    elif args.command == "process":
        with open(args.inbox, encoding="utf-8") as fh:
            messages = json.load(fh)
        result = process_inbox(messages, load_catalog(args.catalog), shop=args.shop)
        print_report(result)
        if args.out:
            with open(args.out, "w", encoding="utf-8") as fh:
                json.dump(result, fh, ensure_ascii=False, indent=2)
            print("\nSaved to " + args.out)
    return 0


if __name__ == "__main__":
    sys.exit(main())
