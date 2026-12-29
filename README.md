# SellPilot 🛍️

**Your 24/7 sales-help assistant: it reads customer DMs, understands
what they are asking, and drafts the reply — in English or Hinglish —
so you just review and send. Even at 3 AM, no customer waits.**

Free and open-source. No API key, no installs, no monthly fees:
one Python file, standard library only, runs offline on any computer.

> ⚠️ **Honest note first.** The viral version of this looks like an AI
> that secretly runs your Instagram/WhatsApp and sells while you sleep.
> SellPilot is the honest, ban-safe version of that idea:
>
> - It does **not** log in to Instagram, WhatsApp, or any other app.
> - It **never sends a message by itself.** Every reply is a draft you
>   review and send with your own finger. Auto-DM tools get accounts
>   banned; drafts never do.
> - It uses **no AI API** (so it costs ₹0 forever). Understanding is
>   keyword-based — price / delivery / discount / order / payment /
>   stock / complaint / greeting, in English + Hinglish. It only knows
>   the patterns in the code, and you can add your customers' own words
>   in one minute (see "Make it yours" below).
>
> What you actually get: paste the day's customer messages in, get
> ready replies + a hot/warm/cold lead list + a follow-up queue out.
> Ten minutes of typing becomes two minutes of reviewing.

---

## The 30-second explanation

1. **Read** — you give SellPilot customer messages (a JSON inbox file,
   or one message at a time).
2. **Understand** — it detects the intent (price? delivery? order?
   complaint?), the language (English/Hinglish), and which product
   from your catalog they mean.
3. **Draft** — it writes a reply using your real price and delivery
   time, scores the lead (hot ≥ 80, warm ≥ 50, cold below), and puts
   hot/warm leads into a follow-up queue for tomorrow.
4. **You send** — copy, paste, done. Complaints always get an apology
   draft first, never a sales pitch.

## Quick start (2 minutes)

You need Python 3.8+ (already on most computers; check with
`python3 --version`).

```bash
git clone https://github.com/bruhphen/sellpilot.git
cd sellpilot
python3 sellpilot.py demo
```

You will see 6 demo customers sorted hottest-first, with a drafted
reply for each and a follow-up queue. That is the whole tool working.

### Draft a reply to one message

```bash
python3 sellpilot.py reply "Bhaiya is kurti ka price kya hai?"
python3 sellpilot.py reply "What is the price of the earbuds?"
```

### Process your real inbox

1. Put your products in a catalog file (copy `examples/catalog.json`):

   ```json
   [{"name": "Cotton Kurti", "aliases": ["kurti"], "price": 799, "delivery_days": 4}]
   ```

   `aliases` = the short names customers actually type.

2. Put customer messages in an inbox file (copy `examples/inbox.json`):

   ```json
   [{"customer": "priya.sharma", "text": "Kurti ka price kya hai?"}]
   ```

3. Run it, with your shop name:

   ```bash
   python3 sellpilot.py --shop "Priya Fashion" process examples/inbox.json \
       --catalog examples/catalog.json --out drafts.json
   ```

   Drafts print on screen (hottest lead first) and also save to
   `drafts.json` if you pass `--out`.

## Example output

```
[HOT | order | score 90] rohit_k: 'Earbuds order karna hai, COD available hai kya?'
  -> Bahut badhiya choice! Wireless Earbuds (₹1,299) — bas apna naam,
     poora address aur phone number bhej do, main abhi order confirm
     kar deta hu.

[HOT | price | score 80] priya.sharma: 'Hi bhaiya, is kurti ka price kya hai?'
  -> Hi! Cotton Kurti ka price ₹799 hai. Delivery 4 din me ho jati hai.
     Ek book kar du aapke liye?
```

## How lead scoring works

| Customer asks about | Base score | Lead |
|---|---|---|
| Order / booking | 90 | 🔥 Hot |
| Payment / UPI / COD | 85 | 🔥 Hot |
| Price | 70 (+10 if a product is named) | Warm → Hot |
| Discount | 65 (+10 with product) | Warm |
| Delivery time | 60 (+10 with product) | Warm |
| Stock / availability | 55 (+10 with product) | Warm |
| Complaint / refund | 40 | Handle first, sell later |
| Just "Hi" | 20 | Cold |

Hot and warm leads (except complaints) land in the follow-up queue
with a ready "kal aapne puchha tha…" message for the next day.

## Make it yours (this is where the magic actually is)

Open `sellpilot.py` — everything is in one readable file:

- **`INTENT_PATTERNS`** — add your customers' words. If your buyers say
  "bhai rate batao" or "cod milega", those words go here.
- **`TEMPLATES`** — rewrite the replies in your own voice, English and
  Hinglish separately. Keep `{product}`, `{price}`, `{delivery_days}`
  and `{shop}` placeholders.
- **Catalog `aliases`** — every nickname your products get in DMs.

## Using it with Claude / ChatGPT instead

`skills/sales-dm-assistant.md` is a copy-paste prompt that turns any AI
chat into the same assistant: paste your catalog + the customer's
message, get a draft reply + lead score. Use whichever route you like;
the Python tool is free forever and works offline.

## FAQ

**Will this get my Instagram banned?**
No. SellPilot never touches your account. You read drafts and send
them yourself, exactly like typing — only faster.

**Does it reply automatically at night?**
No, and be careful with tools that promise that: auto-DM violates
Instagram/WhatsApp rules and risks your account. SellPilot's job is
that when you wake up, every reply is already written and sorted by
who is most likely to buy.

**What if it misunderstands a message?**
It falls back to a polite "thoda aur batao" draft instead of guessing
a price. Add the missed words to `INTENT_PATTERNS` and it will know
them next time.

**Can I use it for WhatsApp / website chat / comments?**
Yes — anywhere you can copy message text from. The inbox is just text.

## Tests

```bash
python3 -m unittest discover tests -v
```

11 tests cover intent priority (complaint beats order), language
detection, catalog pricing in replies, lead scoring, and the
never-auto-send guarantee.

## Licence

MIT — free to use, copy, and sell with. See `LICENSE`.

---

Made by [@bruhphen](https://github.com/bruhphen) — free AI tools daily.
