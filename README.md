# Discord Community Bot — Meeting notes → Row 1 Kanban

Paste meeting notes → LLM (function calling) extracts tasks, owner, deadline → cards added to Row 1 Kanban → weekly status email draft.
Includes a Discord bot (`/meeting /board /report /doubt /quiz /remind`) and a responsive web UI.

## Run
```bash
python -m venv venv && source venv/bin/activate      # Windows: venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env                                   # fill keys
python server.py                                       # web UI -> http://localhost:5000
python bot.py                                          # Discord bot (needs DISCORD_TOKEN)
```
Without Row 1 keys, a local board (`data/board.json`) is used so you can test immediately.

## Row 1 API
Edit `kanban.py` (`_url`, payload fields) to match Row 1's real endpoints.

## Structure
`agent.py` LLM tools + agent loop · `kanban.py` Row 1 client · `server.py` Flask API · `bot.py` Discord · `static/index.html` UI
