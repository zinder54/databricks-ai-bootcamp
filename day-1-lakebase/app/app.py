"""
DataExpert Task 1 - Support Ticket Tracker

Flask app backed by Databricks Lakebase Postgres (project "dataexpert-task",
branch "production"). Tables: tickets, ticket_messages. Neither table uses
sequences, so new IDs are generated with COALESCE(MAX(id), 0) + 1.
"""

from datetime import date, datetime

from flask import Flask, jsonify, render_template, request

import lakebase

app = Flask(__name__)

STATUSES = ["open", "in_progress", "resolved"]
PRIORITIES = ["low", "medium", "high", "urgent"]


def _jsonify_rows(rows):
    """JSON-encode rows, converting datetime/date values to ISO strings."""
    clean = []
    for row in rows:
        clean.append({k: v.isoformat() if isinstance(v, (datetime, date)) else v for k, v in dict(row).items()})
    return clean


def _error(message, code=400):
    return jsonify({"error": message}), code


@app.get("/")
def index():
    return render_template("index.html")


@app.get("/api/health")
def health():
    try:
        lakebase.run_query("SELECT 1")
        return jsonify({"status": "ok", "database": "connected"})
    except Exception as exc:  # noqa: BLE001
        return jsonify({"status": "error", "detail": str(exc)}), 500


@app.get("/api/stats")
def stats():
    tickets = lakebase.run_query(
        """
        SELECT
            COUNT(*)                                AS total,
            COUNT(*) FILTER (WHERE status = 'open')        AS open,
            COUNT(*) FILTER (WHERE status = 'in_progress') AS in_progress,
            COUNT(*) FILTER (WHERE status = 'resolved')    AS resolved
        FROM tickets
        """
    )[0]
    messages = lakebase.run_query("SELECT COUNT(*) AS total FROM ticket_messages")[0]
    return jsonify(
        {
            "tickets": int(tickets["total"]),
            "open": int(tickets["open"]),
            "in_progress": int(tickets["in_progress"]),
            "resolved": int(tickets["resolved"]),
            "messages": int(messages["total"]),
        }
    )


@app.get("/api/tickets")
def list_tickets():
    status = request.args.get("status")
    if status and status not in STATUSES:
        return _error(f"Unknown status '{status}'. Valid: {STATUSES}")
    rows = lakebase.run_query(
        """
        SELECT t.ticket_id, t.title, t.status, t.created_by, t.created_at, t.ticket_priority,
               (SELECT COUNT(*) FROM ticket_messages m WHERE m.ticket_id = t.ticket_id) AS message_count
        FROM tickets t
        WHERE (%s IS NULL OR t.status = %s)
        ORDER BY t.ticket_id DESC
        """,
        (status, status),
    )
    return jsonify(_jsonify_rows(rows))


@app.post("/api/tickets")
def create_ticket():
    data = request.get_json(silent=True) or {}
    title = (data.get("title") or "").strip()
    created_by = (data.get("created_by") or "").strip()
    priority = data.get("priority") or "medium"
    first_message = (data.get("message") or "").strip()

    if not title:
        return _error("Title is required.")
    if not created_by:
        return _error("Created-by (your name) is required.")
    if priority not in PRIORITIES:
        return _error(f"Unknown priority '{priority}'. Valid: {PRIORITIES}")

    rows = lakebase.run_write_returning(
        """
        INSERT INTO tickets (ticket_id, title, status, created_by, created_at, ticket_priority)
        SELECT COALESCE(MAX(ticket_id), 0) + 1, %s, 'open', %s, NOW(), %s
        FROM tickets
        RETURNING ticket_id
        """,
        (title, created_by, priority),
    )
    ticket_id = rows[0]["ticket_id"]

    if first_message:
        lakebase.run_write(
            """
            INSERT INTO ticket_messages (message_id, ticket_id, message_text, author, created_at)
            SELECT COALESCE(MAX(message_id), 0) + 1, %s, %s, %s, NOW()
            FROM ticket_messages
            """,
            (ticket_id, first_message, created_by),
        )
    return jsonify({"ticket_id": ticket_id}), 201


@app.get("/api/tickets/<int:ticket_id>")
def get_ticket(ticket_id):
    rows = lakebase.run_query("SELECT * FROM tickets WHERE ticket_id = %s", (ticket_id,))
    if not rows:
        return _error("Ticket not found.", 404)
    messages = lakebase.run_query(
        "SELECT * FROM ticket_messages WHERE ticket_id = %s ORDER BY created_at, message_id",
        (ticket_id,),
    )
    return jsonify({"ticket": _jsonify_rows(rows)[0], "messages": _jsonify_rows(messages)})


@app.patch("/api/tickets/<int:ticket_id>")
def update_ticket(ticket_id):
    data = request.get_json(silent=True) or {}
    updates, params = [], []
    if "status" in data:
        if data["status"] not in STATUSES:
            return _error(f"Unknown status '{data['status']}'. Valid: {STATUSES}")
        updates.append("status = %s")
        params.append(data["status"])
    if "priority" in data:
        if data["priority"] not in PRIORITIES:
            return _error(f"Unknown priority '{data['priority']}'. Valid: {PRIORITIES}")
        updates.append("ticket_priority = %s")
        params.append(data["priority"])
    if not updates:
        return _error("Nothing to update. Provide 'status' and/or 'priority'.")
    params.append(ticket_id)
    affected = lakebase.run_write(
        f"UPDATE tickets SET {', '.join(updates)} WHERE ticket_id = %s", tuple(params)
    )
    if not affected:
        return _error("Ticket not found.", 404)
    return jsonify({"updated": affected})


@app.delete("/api/tickets/<int:ticket_id>")
def delete_ticket(ticket_id):
    lakebase.run_write("DELETE FROM ticket_messages WHERE ticket_id = %s", (ticket_id,))
    affected = lakebase.run_write("DELETE FROM tickets WHERE ticket_id = %s", (ticket_id,))
    if not affected:
        return _error("Ticket not found.", 404)
    return jsonify({"deleted": affected})


@app.post("/api/tickets/<int:ticket_id>/messages")
def add_message(ticket_id):
    data = request.get_json(silent=True) or {}
    author = (data.get("author") or "").strip()
    text = (data.get("message_text") or "").strip()
    if not author:
        return _error("Author is required.")
    if not text:
        return _error("Message text is required.")

    exists = lakebase.run_query("SELECT 1 FROM tickets WHERE ticket_id = %s", (ticket_id,))
    if not exists:
        return _error("Ticket not found.", 404)

    rows = lakebase.run_write_returning(
        """
        INSERT INTO ticket_messages (message_id, ticket_id, message_text, author, created_at)
        SELECT COALESCE(MAX(message_id), 0) + 1, %s, %s, %s, NOW()
        FROM ticket_messages
        RETURNING message_id
        """,
        (ticket_id, text, author),
    )
    return jsonify({"message_id": rows[0]["message_id"]}), 201


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=8000)
