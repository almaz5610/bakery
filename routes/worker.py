from datetime import date, datetime
from flask import Flask, render_template, request, redirect, url_for, flash, Blueprint
from flask_sqlalchemy import SQLAlchemy
from extensions import db
from sqlalchemy import text
from sqlalchemy.exc import ProgrammingError

worker = Blueprint('worker', __name__)

@worker.route("/worker_table")
def worker_table():
    rows = db.session.execute(
        text("""
            SELECT w.ID, w.FullName, p.Position AS Position, w.Salary, w.Address, w.Phone
            FROM Workers w
            JOIN Positions p ON w.Position = p.ID
            ORDER BY w.FullName ASC 
        """)
    ).fetchall()
    return render_template("worker_table.html", rows=rows)


@worker.route("/worker_add", methods=["GET", "POST"])
def worker_add():
    if request.method == "POST":
        fullname = request.form["fullname"]
        position_id = int(request.form["position_id"])
        salary = request.form["salary"]
        address = request.form["address"]
        phone = request.form["phone"]

        try:
            db.session.execute(
                text("""
                    INSERT INTO Workers (FullName, Position, Salary, Address, Phone) VALUES
                        (:fullname, :position_id, :salary, :address, :phone);
                    """),
                {
                    "fullname": fullname,
                    "position_id": position_id,
                    "salary": salary,
                    "address": address,
                    "phone": phone,
                }
            )
            db.session.commit()
            return redirect(url_for("worker.worker_table"))
        except ProgrammingError as e:
            db.session.rollback()

            error_message = "Ошибка при добавлении."

            positions = db.session.execute(text("SELECT ID, Position FROM Positions ORDER BY Position ASC")).fetchall()

            return render_template("worker_add.html", positions=positions, error_message=error_message)

    positions = db.session.execute(text("SELECT ID, Position FROM Positions ORDER BY Position ASC")).fetchall()

    return render_template("worker_add.html", positions=positions)


@worker.route("/worker_edit/<int:worker_id>", methods=["GET", "POST"])
def worker_edit(worker_id):
    row = db.session.execute(
        text("""
            SELECT w.ID, w.FullName, w.Position, p.Position AS PositionName, w.Salary, w.Address, w.Phone
            FROM Workers w
            JOIN Positions p ON w.Position = p.ID
            WHERE w.ID = :id
            """),
        {"id": worker_id}
    ).fetchone()

    error_message = None

    if request.method == "POST":
        fullname = request.form["fullname"]
        position_id = request.form["position_id"]
        salary = request.form["salary"]
        address = request.form["address"]
        phone = request.form["phone"]

        try:
            db.session.execute(
                text("UPDATE Workers SET FullName=:fn, Position=:pos, Salary=:s, Address=:a, Phone=:p WHERE ID=:id"),
                {"fn": fullname, "pos": position_id, "s": salary, "a": address, "p": phone, "id": worker_id}
            )
            db.session.commit()
            row = db.session.execute(
                text("""
                     SELECT w.ID, w.FullName, w.Position, p.Position AS PositionName, w.Salary, w.Address, w.Phone
                     FROM Workers w
                     JOIN Positions p ON w.Position = p.ID
                     WHERE w.ID = :id
                     """),
                {"id": worker_id}
            ).fetchone()
            error_message = "Запись изменена."
            positions = db.session.execute(text("SELECT ID, Position FROM Positions ORDER BY Position ASC")).fetchall()
            return render_template("worker_edit.html", row=row, positions=positions, error_message=error_message)
        except ProgrammingError as e:
            db.session.rollback()

            error_message = "Ошибка при обновлении записи."
            positions = db.session.execute(text("SELECT ID, Position FROM Positions")).fetchall()
            return render_template("worker_edit.html", row=row, positions=positions, error_message=error_message)

    positions = db.session.execute(text("SELECT ID, Position FROM Positions")).fetchall()

    return render_template("worker_edit.html", row=row, positions=positions, error_message=error_message)