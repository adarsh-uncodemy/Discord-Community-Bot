from dotenv import load_dotenv
load_dotenv()
import os
from flask import Flask, jsonify, request, send_from_directory
import agent

app = Flask(__name__, static_folder="static")


@app.get("/")
def home():
    return send_from_directory("static", "index.html")


@app.get("/api/tasks")
def tasks():
    return jsonify(agent.board.list_cards())


@app.post("/api/extract")
def extract():
    notes = (request.json or {}).get("notes", "").strip()
    if len(notes) < 20:
        return jsonify(error="Paste at least a few lines of meeting notes."), 400
    try:
        return jsonify(created=agent.extract_and_add(notes))
    except Exception as e:
        return jsonify(error=str(e)), 500


@app.patch("/api/tasks/<cid>")
def move(cid):
    try:
        return jsonify(agent.board.move_card(cid, (request.json or {}).get("column", "")))
    except Exception as e:
        return jsonify(error=str(e)), 400


@app.post("/api/report")
def report():
    try:
        return jsonify(agent.weekly_report(os.getenv("REPORT_TO", "")))
    except Exception as e:
        return jsonify(error=str(e)), 500


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.getenv("PORT", 5000)), debug=True)
