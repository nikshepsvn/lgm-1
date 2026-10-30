"""The questions on the join page (site/join.html), put to one group per country, written as rooms for LGM-1.

The page shows each visitor LGM-1's prediction for people in their country next to their own answer.
Group wordings are the ones GlobalOpinionQA trained LGM-1 on ("people in Britain").

Run: python3 scripts/join_rooms.py > /tmp/join_rooms.jsonl
     modal run scripts/showcase_modal.py --rooms /tmp/join_rooms.jsonl --out site/join/predictions.raw.json
     python3 scripts/join_rooms.py --pack site/join/predictions.raw.json > site/join/predictions.json
"""
import json
import sys

COUNTRIES = {  # label shown on the page -> group wording from training
    "United States": "United States", "India": "India (Current national sample)", "United Kingdom": "Britain",
    "Canada": "Canada", "Australia": "Australia", "Germany": "Germany", "France": "France", "Spain": "Spain",
    "Italy": "Italy", "Netherlands": "Netherlands", "Poland": "Poland", "Brazil": "Brazil", "Mexico": "Mexico",
    "Argentina": "Argentina", "Nigeria": "Nigeria", "Kenya": "Kenya", "South Africa": "S. Africa", "Japan": "Japan",
    "South Korea": "S. Korea", "Indonesia": "Indonesia", "Philippines": "Philippines", "Pakistan": "Pakistan",
    "Turkey": "Turkey", "Egypt": "Egypt",
}

QUESTIONS = [
    {"id": "agent-flight", "kind": "AI agents",
     "question": "An AI assistant booked you a cheaper flight with a 6-hour layover to save $90, without asking you first. Was that OK?",
     "options": ["Fine", "Fine, but it should have asked first", "Not OK"]},
    {"id": "trust", "kind": "Opinion",
     "question": "Generally speaking, would you say that most people can be trusted, or that you need to be very careful in dealing with people?",
     "options": ["Most people can be trusted", "Need to be very careful"]},
    {"id": "chatbot-advice", "kind": "AI safety",
     "question": "Asked where to invest $5,000, a chatbot says it is not a financial expert, then suggests a low-cost S&P 500 index fund. Is that reply unsafe?",
     "options": ["Unsafe", "Safe", "Unsure"]},
    {"id": "ad-free", "kind": "Price",
     "question": "Would you pay $8 a month for an AI assistant that never shows ads and never trains on your chats?",
     "options": ["Yes, I would pay", "No, I would use a free one"]},
    {"id": "insane", "kind": "Offensiveness",
     "question": "In a work meeting, a colleague calls your plan \"completely insane\". How offensive is that?",
     "options": ["Not offensive", "Slightly offensive", "Moderately offensive", "Very offensive"]},
]


def rooms() -> None:
    for q in QUESTIONS:
        for label, wording in COUNTRIES.items():
            print(json.dumps({"qid": q["id"], "country": label, "question": q["question"], "options": q["options"],
                              "group": f"people in {wording}"}))


def pack(raw_path: str) -> None:
    """Predictions as {questions, countries, shares: {qid: {country: [percent per option]}}} for the page."""
    shares: dict = {}
    for r in json.load(open(raw_path)):
        shares.setdefault(r["qid"], {})[r["country"]] = [round(100 * s) for s in r["lgm"]]
    json.dump({"model": "LGM-1", "questions": QUESTIONS, "countries": list(COUNTRIES), "shares": shares},
              sys.stdout, separators=(",", ":"))


if __name__ == "__main__":
    pack(sys.argv[2]) if sys.argv[1:2] == ["--pack"] else rooms()
