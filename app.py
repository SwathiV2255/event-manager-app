"""
Event Management & RSVP System
--------------------------------
A simple Flask web app to create events, let people RSVP,
track attendees, handle waitlists, and show event summaries.

Data is stored in plain JSON files inside the data/ folder
(no database needed - this is what the assignment calls
"File handling for events and attendees").
"""

from flask import Flask, render_template, request, redirect, url_for, flash
from datetime import datetime, date
import json
import os
import uuid

app = Flask(__name__)
app.secret_key = "change-this-secret-key"  # needed for flash messages

# ---------------------------------------------------------
# FILE PATHS
# ---------------------------------------------------------
DATA_DIR = os.path.join(os.path.dirname(__file__), "data")
EVENTS_FILE = os.path.join(DATA_DIR, "events.json")
ATTENDEES_FILE = os.path.join(DATA_DIR, "attendees.json")
FEEDBACK_FILE = os.path.join(DATA_DIR, "feedback.json")


# ---------------------------------------------------------
# FILE HANDLING HELPER FUNCTIONS
# (Kept separate/modular as required by the guidelines)
# ---------------------------------------------------------
def load_json(filepath):
    """Read a JSON file and return its data. Returns [] if file
    is missing or broken, instead of crashing the app."""
    try:
        if not os.path.exists(filepath):
            return []
        with open(filepath, "r") as f:
            content = f.read().strip()
            if not content:
                return []
            return json.loads(content)
    except (json.JSONDecodeError, IOError) as e:
        print(f"Error reading {filepath}: {e}")
        return []


def save_json(filepath, data):
    """Write data back to a JSON file safely."""
    try:
        with open(filepath, "w") as f:
            json.dump(data, f, indent=4)
        return True
    except IOError as e:
        print(f"Error writing {filepath}: {e}")
        return False


def load_events():
    return load_json(EVENTS_FILE)


def save_events(events):
    return save_json(EVENTS_FILE, events)


def load_attendees():
    return load_json(ATTENDEES_FILE)


def save_attendees(attendees):
    return save_json(ATTENDEES_FILE, attendees)


def load_feedback():
    return load_json(FEEDBACK_FILE)


def save_feedback(feedback):
    return save_json(FEEDBACK_FILE, feedback)


# ---------------------------------------------------------
# CALCULATION / LOGIC FUNCTIONS
# (Separate calculation functions, as required)
# ---------------------------------------------------------
def get_event_by_id(event_id):
    """Find a single event dict by its id."""
    events = load_events()
    for event in events:
        if event["id"] == event_id:
            return event
    return None


def get_attendees_for_event(event_id):
    """Return all attendee records for a specific event."""
    attendees = load_attendees()
    return [a for a in attendees if a["event_id"] == event_id]


def count_confirmed_attendees(event_id):
    """Count how many people are CONFIRMED (not waitlisted) for an event."""
    attendees = get_attendees_for_event(event_id)
    return len([a for a in attendees if a["status"] == "confirmed"])


def check_capacity_and_status(event):
    """
    Core waitlist logic:
    If confirmed attendees < capacity -> new person is 'confirmed'
    Else -> new person goes on the 'waitlist'
    """
    confirmed_count = count_confirmed_attendees(event["id"])
    capacity = int(event["capacity"])
    if confirmed_count < capacity:
        return "confirmed"
    else:
        return "waitlist"


def is_upcoming(event_date_str):
    """Return True if the event date is today or in the future."""
    try:
        event_date = datetime.strptime(event_date_str, "%Y-%m-%d").date()
        return event_date >= date.today()
    except ValueError:
        return False


def split_upcoming_past(events):
    """Split all events into two lists: upcoming and past."""
    upcoming, past = [], []
    for event in events:
        if is_upcoming(event["date"]):
            upcoming.append(event)
        else:
            past.append(event)
    upcoming.sort(key=lambda e: e["date"])
    past.sort(key=lambda e: e["date"], reverse=True)
    return upcoming, past


def calculate_event_summary(event):
    """
    Calculate summary stats for one event:
    total registered, confirmed, waitlisted, and revenue (if ticketed).
    """
    attendees = get_attendees_for_event(event["id"])
    total_registered = len(attendees)
    confirmed = len([a for a in attendees if a["status"] == "confirmed"])
    waitlisted = len([a for a in attendees if a["status"] == "waitlist"])

    price = float(event.get("price", 0) or 0)
    revenue = confirmed * price if price > 0 else 0

    return {
        "total_registered": total_registered,
        "confirmed": confirmed,
        "waitlisted": waitlisted,
        "revenue": revenue,
        "is_ticketed": price > 0,
        "price": price,
    }


def send_confirmation_message_simulation(name, email, event_name, status):
    """
    Bonus feature: simulate sending a confirmation email/SMS.
    In a real app this would call an email/SMS API.
    Here we just print it to the console (server log) and
    return the message so it can be shown to the user too.
    """
    if status == "confirmed":
        message = f"Hi {name}, your RSVP for '{event_name}' is CONFIRMED! See you there."
    else:
        message = f"Hi {name}, '{event_name}' is full. You've been added to the WAITLIST."
    print(f"[SIMULATED MESSAGE to {email}]: {message}")
    return message


# ---------------------------------------------------------
# ROUTES
# ---------------------------------------------------------
@app.route("/")
def home():
    """Home page: shows upcoming and past events."""
    try:
        events = load_events()
        upcoming, past = split_upcoming_past(events)
        return render_template("index.html", upcoming=upcoming, past=past)
    except Exception as e:
        flash(f"Something went wrong loading events: {e}", "error")
        return render_template("index.html", upcoming=[], past=[])


@app.route("/create", methods=["GET", "POST"])
def create_event():
    """Create a new event."""
    if request.method == "POST":
        try:
            name = request.form.get("name", "").strip()
            event_date = request.form.get("date", "").strip()
            venue = request.form.get("venue", "").strip()
            capacity = request.form.get("capacity", "").strip()
            description = request.form.get("description", "").strip()
            price = request.form.get("price", "0").strip()

            if not name or not event_date or not venue or not capacity:
                flash("Please fill in all required fields.", "error")
                return redirect(url_for("create_event"))

            try:
                datetime.strptime(event_date, "%Y-%m-%d")
            except ValueError:
                flash("Date must be in YYYY-MM-DD format.", "error")
                return redirect(url_for("create_event"))

            if not capacity.isdigit() or int(capacity) <= 0:
                flash("Capacity must be a positive whole number.", "error")
                return redirect(url_for("create_event"))

            try:
                price_value = float(price) if price else 0.0
                if price_value < 0:
                    raise ValueError
            except ValueError:
                flash("Price must be a valid non-negative number.", "error")
                return redirect(url_for("create_event"))

            events = load_events()
            new_event = {
                "id": str(uuid.uuid4())[:8],
                "name": name,
                "date": event_date,
                "venue": venue,
                "capacity": int(capacity),
                "description": description,
                "price": price_value,
            }
            events.append(new_event)
            save_events(events)

            flash(f"Event '{name}' created successfully!", "success")
            return redirect(url_for("home"))

        except Exception as e:
            flash(f"Error creating event: {e}", "error")
            return redirect(url_for("create_event"))

    return render_template("create_event.html")


@app.route("/event/<event_id>")
def event_detail(event_id):
    """Show one event's details plus the RSVP form."""
    event = get_event_by_id(event_id)
    if not event:
        flash("Event not found.", "error")
        return redirect(url_for("home"))

    confirmed_count = count_confirmed_attendees(event_id)
    spots_left = max(int(event["capacity"]) - confirmed_count, 0)
    return render_template(
        "event_detail.html", event=event, spots_left=spots_left
    )


@app.route("/event/<event_id>/rsvp", methods=["POST"])
def rsvp(event_id):
    """Handle a new RSVP submission for an event."""
    event = get_event_by_id(event_id)
    if not event:
        flash("Event not found.", "error")
        return redirect(url_for("home"))

    try:
        name = request.form.get("name", "").strip()
        email = request.form.get("email", "").strip()
        phone = request.form.get("phone", "").strip()

        if not name or not email:
            flash("Name and email are required to RSVP.", "error")
            return redirect(url_for("event_detail", event_id=event_id))

        if "@" not in email or "." not in email:
            flash("Please enter a valid email address.", "error")
            return redirect(url_for("event_detail", event_id=event_id))

        status = check_capacity_and_status(event)

        attendees = load_attendees()
        new_attendee = {
            "id": str(uuid.uuid4())[:8],
            "event_id": event_id,
            "name": name,
            "email": email,
            "phone": phone,
            "status": status,
            "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        }
        attendees.append(new_attendee)
        save_attendees(attendees)

        message = send_confirmation_message_simulation(
            name, email, event["name"], status
        )
        flash(message, "success" if status == "confirmed" else "info")
        return redirect(url_for("event_detail", event_id=event_id))

    except Exception as e:
        flash(f"Error processing RSVP: {e}", "error")
        return redirect(url_for("event_detail", event_id=event_id))


@app.route("/event/<event_id>/attendees")
def attendees_list(event_id):
    """Show the list of attendees for an event."""
    event = get_event_by_id(event_id)
    if not event:
        flash("Event not found.", "error")
        return redirect(url_for("home"))

    attendees = get_attendees_for_event(event_id)
    confirmed = [a for a in attendees if a["status"] == "confirmed"]
    waitlisted = [a for a in attendees if a["status"] == "waitlist"]
    return render_template(
        "attendees.html", event=event, confirmed=confirmed, waitlisted=waitlisted
    )


@app.route("/event/<event_id>/summary")
def event_summary(event_id):
    """Show the summary/stats page for an event."""
    event = get_event_by_id(event_id)
    if not event:
        flash("Event not found.", "error")
        return redirect(url_for("home"))

    summary = calculate_event_summary(event)
    return render_template("summary.html", event=event, summary=summary)


@app.route("/event/<event_id>/feedback", methods=["GET", "POST"])
def feedback(event_id):
    """Bonus feature: collect feedback for a (usually past) event."""
    event = get_event_by_id(event_id)
    if not event:
        flash("Event not found.", "error")
        return redirect(url_for("home"))

    if request.method == "POST":
        try:
            name = request.form.get("name", "").strip()
            rating = request.form.get("rating", "").strip()
            comments = request.form.get("comments", "").strip()

            if not name or not rating:
                flash("Name and rating are required.", "error")
                return redirect(url_for("feedback", event_id=event_id))

            if not rating.isdigit() or not (1 <= int(rating) <= 5):
                flash("Rating must be a number from 1 to 5.", "error")
                return redirect(url_for("feedback", event_id=event_id))

            all_feedback = load_feedback()
            all_feedback.append({
                "id": str(uuid.uuid4())[:8],
                "event_id": event_id,
                "name": name,
                "rating": int(rating),
                "comments": comments,
            })
            save_feedback(all_feedback)
            flash("Thank you for your feedback!", "success")
            return redirect(url_for("event_detail", event_id=event_id))

        except Exception as e:
            flash(f"Error saving feedback: {e}", "error")

    return render_template("feedback.html", event=event)


@app.route("/calendar")
def calendar_view():
    """Bonus feature: a simple calendar-style view of all events grouped by month."""
    try:
        events = load_events()
        grouped = {}
        for event in events:
            try:
                event_date = datetime.strptime(event["date"], "%Y-%m-%d")
                month_key = event_date.strftime("%B %Y")
            except ValueError:
                month_key = "Unknown Date"
            grouped.setdefault(month_key, []).append(event)

        for month in grouped:
            grouped[month].sort(key=lambda e: e["date"])

        return render_template("calendar.html", grouped=grouped)
    except Exception as e:
        flash(f"Error loading calendar: {e}", "error")
        return render_template("calendar.html", grouped={})


if __name__ == "__main__":
    app.run(debug=True, port=8080)