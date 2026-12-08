"""LLM agent: function calling to turn meeting notes into Kanban cards + weekly report draft."""
import os, datetime
from anthropic import Anthropic
from kanban import Board

MODEL = os.getenv("LLM_MODEL", "claude-sonnet-4-6")
client = Anthropic()
board = Board()

CREATE_TASK = {
    "name": "create_task",
    "description": "Add one action item from the meeting to the Kanban board (Row 1).",
    "input_schema": {"type": "object", "properties": {
        "title": {"type": "string", "description": "Short imperative task title"},
        "owner": {"type": "string", "description": "Person responsible, or 'Unassigned'"},
        "deadline": {"type": "string", "description": "ISO date YYYY-MM-DD, or empty if none"},
        "priority": {"type": "string", "enum": ["low", "medium", "high"]}},
        "required": ["title", "owner"]},
}
DRAFT_EMAIL = {
    "name": "draft_email",
    "description": "Return the finished weekly status report email.",
    "input_schema": {"type": "object", "properties": {
        "subject": {"type": "string"}, "body": {"type": "string"}},
        "required": ["subject", "body"]},
}


def extract_and_add(notes: str):
    """Agent loop: model calls create_task once per action item; we run each against the board."""
    today = datetime.date.today().isoformat()
    system = (f"Today is {today}. Read the meeting notes and call create_task for EVERY action item. "
              "Resolve relative dates (e.g. 'Friday') to ISO dates. Do not invent owners.")
    messages = [{"role": "user", "content": notes}]
    created = []
    for _ in range(6):
        res = client.messages.create(model=MODEL, max_tokens=2000, system=system,
                                     tools=[CREATE_TASK], messages=messages)
        messages.append({"role": "assistant", "content": res.content})
        calls = [b for b in res.content if b.type == "tool_use"]
        if not calls:
            break
        results = []
        for c in calls:
            try:
                card = board.add_card(**c.input)
                created.append(card)
                out = f"created card {card['id']}"
            except Exception as e:  # report failure back to the model
                out = f"error: {e}"
            results.append({"type": "tool_result", "tool_use_id": c.id, "content": out})
        messages.append({"role": "user", "content": results})
    return created


def weekly_report(to=""):
    cards = board.list_cards()
    lines = "\n".join(f"- [{c['column']}] {c['title']} | {c['owner']} | due {c.get('deadline') or 'n/a'} | {c.get('priority','')}"
                      for c in cards) or "(board is empty)"
    res = client.messages.create(
        model=MODEL, max_tokens=1500,
        system="Write a concise, friendly weekly status email: Done, In progress, Upcoming/overdue, Blockers. "
               f"Today is {datetime.date.today().isoformat()}.",
        tools=[DRAFT_EMAIL], tool_choice={"type": "tool", "name": "draft_email"},
        messages=[{"role": "user", "content": f"Board snapshot:\n{lines}\nRecipient: {to or 'team'}"}])
    for b in res.content:
        if b.type == "tool_use":
            return b.input
    return {"subject": "Weekly status", "body": lines}


def ask(prompt: str, system: str = "You are a helpful community mentor. Be concise.") -> str:
    res = client.messages.create(model=MODEL, max_tokens=800, system=system,
                                 messages=[{"role": "user", "content": prompt}])
    return "".join(b.text for b in res.content if b.type == "text")
