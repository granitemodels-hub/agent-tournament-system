"""
Agent Tournament API Server
Flask REST API for the multi-agent championship system.
Built by Granite Models Automations.
"""

import os
from flask import Flask, jsonify, request
from tournament import TournamentEngine, STRATEGY_CARDS

app = Flask(__name__)
engine = TournamentEngine()


@app.route("/")
def index():
    return jsonify({
        "service": "Agent Tournament System",
        "version": "1.0.0",
        "endpoints": [
            "GET  /api/summary",
            "GET  /api/standings",
            "GET  /api/standings/<card>",
            "GET  /api/leaderboard?top=20",
            "GET  /api/agent/<agent_id>",
            "POST /api/round",
            "POST /api/round/batch?count=5",
            "GET  /api/rotation-log",
        ],
    })

@app.route("/api/summary")
def api_summary():
    return jsonify(engine.get_summary())


@app.route("/api/standings")
def api_all_standings():
    return jsonify(engine.get_all_standings())


@app.route("/api/standings/<card_name>")
def api_card_standings(card_name):
    valid = [c["name"] for c in STRATEGY_CARDS]
    if card_name not in valid:
        return jsonify({"error": f"Invalid card. Options: {valid}"}), 400
    return jsonify(engine.get_card_standings(card_name))


@app.route("/api/leaderboard")
def api_leaderboard():
    top = request.args.get("top", 20, type=int)
    return jsonify(engine.get_leaderboard(top))


@app.route("/api/agent/<agent_id>")
def api_agent(agent_id):
    agent = engine.get_agent(agent_id)
    if not agent:
        return jsonify({"error": "Agent not found"}), 404
    return jsonify(agent)

@app.route("/api/round", methods=["POST"])
def api_run_round():
    result = engine.run_round()
    return jsonify(result)


@app.route("/api/round/batch", methods=["POST"])
def api_run_batch():
    count = request.args.get("count", 5, type=int)
    count = min(count, 100)  # Safety cap
    results = []
    for _ in range(count):
        results.append(engine.run_round())
    total_rotations = sum(r["rotations"] for r in results)
    return jsonify({
        "rounds_executed": count,
        "total_rotations": total_rotations,
        "results": results,
    })


@app.route("/api/rotation-log")
def api_rotation_log():
    limit = request.args.get("limit", 50, type=int)
    return jsonify(engine.rotation_log[-limit:])


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5001))
    app.run(host="0.0.0.0", port=port, debug=False)