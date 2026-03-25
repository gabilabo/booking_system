from flask import Flask, render_template, request, redirect, flash, jsonify
import sqlite3
from datetime import date
import json

app = Flask(__name__)
app.secret_key = "secret_key"

PROFESSIONALS = ["Barber", "Nail Technician", "Braider"]

SERVICES_BY_PROFESSIONAL = {
    "Barber": ["Haircut", "Beard Trim", "Haircut + Beard"],
    "Nail Technician": ["Manicure", "Pedicure", "Gel Nails"],
    "Braider": ["Braids", "Box Braids", "Cornrows"]
}

TIME_SLOTS = [
    "09:00", "09:30",
    "10:00", "10:30",
    "11:00", "11:30",
    "12:00", "12:30",
    "13:00", "13:30",
    "14:00", "14:30",
    "15:00", "15:30",
    "16:00", "16:30",
    "17:00", "17:30",
    "18:00", "18:30"
]

def get_db_connection():
    conn = sqlite3.connect("database.db")
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = get_db_connection()
    conn.execute("""
        CREATE TABLE IF NOT EXISTS appointments (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            client_name TEXT NOT NULL,
            service TEXT NOT NULL,
            professional TEXT NOT NULL,
            date TEXT NOT NULL,
            time TEXT NOT NULL
        )
    """)
    conn.commit()
    conn.close()

@app.route("/")
def index():
    selected_professional = request.args.get("professional", "")
    today = date.today().isoformat()

    conn = get_db_connection()

    if selected_professional:
        appointments = conn.execute(
            """
            SELECT * FROM appointments
            WHERE professional = ?
            ORDER BY date, time
            """,
            (selected_professional,)
        ).fetchall()
    else:
        appointments = conn.execute(
            "SELECT * FROM appointments ORDER BY date, time"
        ).fetchall()

    conn.close()

    total_appointments = len(appointments)

    return render_template(
        "index.html",
        appointments=appointments,
        professionals=PROFESSIONALS,
        selected_professional=selected_professional,
        total_appointments=total_appointments,
        current_date=today
    )

@app.route("/booked-slots")
def booked_slots():
    professional = request.args.get("professional", "")
    appointment_date = request.args.get("date", "")
    exclude_id = request.args.get("exclude_id", "")

    if not professional or not appointment_date:
        return jsonify([])

    conn = get_db_connection()

    if exclude_id:
        rows = conn.execute(
            """
            SELECT time FROM appointments
            WHERE professional = ? AND date = ? AND id != ?
            """,
            (professional, appointment_date, exclude_id)
        ).fetchall()
    else:
        rows = conn.execute(
            """
            SELECT time FROM appointments
            WHERE professional = ? AND date = ?
            """,
            (professional, appointment_date)
        ).fetchall()

    conn.close()

    times = [row["time"] for row in rows]
    return jsonify(times)

@app.route("/add", methods=["GET", "POST"])
def add():
    if request.method == "POST":
        client_name = request.form["client_name"]
        service = request.form["service"]
        professional = request.form["professional"]
        appointment_date = request.form["date"]
        appointment_time = request.form["time"]

        today = date.today().isoformat()
        if appointment_date < today:
            flash("You cannot create an appointment in the past.")
            return redirect("/add")

        allowed_services = SERVICES_BY_PROFESSIONAL.get(professional, [])
        if service not in allowed_services:
            flash("Invalid service for the selected professional.")
            return redirect("/add")

        if appointment_time not in TIME_SLOTS:
            flash("Invalid time slot selected.")
            return redirect("/add")

        conn = get_db_connection()

        conflict = conn.execute(
            """
            SELECT * FROM appointments
            WHERE professional = ? AND date = ? AND time = ?
            """,
            (professional, appointment_date, appointment_time)
        ).fetchone()

        if conflict:
            conn.close()
            flash("This time slot is already booked.")
            return redirect("/add")

        conn.execute(
            """
            INSERT INTO appointments (client_name, service, professional, date, time)
            VALUES (?, ?, ?, ?, ?)
            """,
            (client_name, service, professional, appointment_date, appointment_time)
        )
        conn.commit()
        conn.close()

        flash("Appointment created successfully.")
        return redirect("/")

    return render_template(
        "add.html",
        professionals=PROFESSIONALS,
        services_by_professional_json=json.dumps(SERVICES_BY_PROFESSIONAL),
        time_slots=TIME_SLOTS,
        current_date=date.today().isoformat()
    )

@app.route("/edit/<int:id>", methods=["GET", "POST"])
def edit(id):
    conn = get_db_connection()
    appointment = conn.execute(
        "SELECT * FROM appointments WHERE id = ?",
        (id,)
    ).fetchone()

    if request.method == "POST":
        client_name = request.form["client_name"]
        service = request.form["service"]
        professional = request.form["professional"]
        appointment_date = request.form["date"]
        appointment_time = request.form["time"]

        today = date.today().isoformat()
        if appointment_date < today:
            conn.close()
            flash("You cannot set an appointment in the past.")
            return redirect(f"/edit/{id}")

        allowed_services = SERVICES_BY_PROFESSIONAL.get(professional, [])
        if service not in allowed_services:
            conn.close()
            flash("Invalid service for the selected professional.")
            return redirect(f"/edit/{id}")

        if appointment_time not in TIME_SLOTS:
            conn.close()
            flash("Invalid time slot selected.")
            return redirect(f"/edit/{id}")

        conflict = conn.execute(
            """
            SELECT * FROM appointments
            WHERE professional = ? AND date = ? AND time = ? AND id != ?
            """,
            (professional, appointment_date, appointment_time, id)
        ).fetchone()

        if conflict:
            conn.close()
            flash("This time slot is already booked.")
            return redirect(f"/edit/{id}")

        conn.execute(
            """
            UPDATE appointments
            SET client_name = ?, service = ?, professional = ?, date = ?, time = ?
            WHERE id = ?
            """,
            (client_name, service, professional, appointment_date, appointment_time, id)
        )
        conn.commit()
        conn.close()

        flash("Appointment updated successfully.")
        return redirect("/")

    conn.close()
    return render_template(
        "edit.html",
        appointment=appointment,
        professionals=PROFESSIONALS,
        services_by_professional_json=json.dumps(SERVICES_BY_PROFESSIONAL),
        time_slots=TIME_SLOTS,
        current_date=date.today().isoformat()
    )

@app.route("/delete/<int:id>", methods=["POST"])
def delete(id):
    conn = get_db_connection()
    conn.execute("DELETE FROM appointments WHERE id = ?", (id,))
    conn.commit()
    conn.close()

    flash("Appointment deleted.")
    return redirect("/")

if __name__ == "__main__":
    init_db()
    app.run(debug=True)