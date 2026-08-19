# Event Management & RSVP System

A simple web app (built with Flask) to create events, let people RSVP,
track attendees, automatically handle waitlists once an event is full,
and view a quick summary (registrations + revenue) for each event.

## Features

- Create events with name, date, venue, capacity, description, and an optional ticket price
- RSVP form for attendees (name, email, phone)
- Automatic waitlist logic — once an event hits capacity, new RSVPs go to a waitlist
- Attendee list view (separated into Confirmed / Waitlisted)
- Event summary page (total registered, confirmed, waitlisted, revenue if ticketed)
- Upcoming vs Past events view on the homepage
- **Bonus:** simulated confirmation message (printed to server console + shown as a flash message)
- **Bonus:** post-event feedback form (rating + comments)
- **Bonus:** simple calendar view, events grouped by month

## Tech Stack

- Python 3 + Flask
- Jinja2 templates (HTML/CSS, no JS framework needed)
- Data stored in JSON files (no database setup required)


## Project Structure

```
event_manager_app/
├── app.py                 # Main Flask app (routes + logic)
├── templates/              # HTML pages (Jinja2)
│   ├── base.html
│   ├── index.html
│   ├── create_event.html
│   ├── event_detail.html
│   ├── attendees.html
│   ├── summary.html
│   ├── feedback.html
│   └── calendar.html
├── static/
│   ├── style.css           # All styling (responsive)
│   └── script.js           # RSVP confirmation prompt
├── data/                    # JSON "database"
│   ├── events.json
│   ├── attendees.json
│   └── feedback.json
├── screenshots/             # App screenshots for this README
├── requirements.txt
└── README.md
```
## Screenshots

### Home Page
![Home Page](screenshots/home.png)

### Create Event
![Create Event](screenshots/create_event.png)

### Attendees List (Confirmed + Waitlisted)
![Attendees](screenshots/attendees.png)