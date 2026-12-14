from datetime import date, datetime
from flask import Flask, render_template, request, redirect, url_for, flash, Blueprint
from flask_sqlalchemy import SQLAlchemy
from extensions import db
from sqlalchemy import text
from sqlalchemy.exc import ProgrammingError

position = Blueprint('position', __name__)

@position.route("/position_table")
def position_table():
    rows = db.session.execute(
        text("""
            SELECT p.ID, p.Position
            FROM Positions p
            ORDER BY p.Position ASC 
        """)
    ).fetchall()
    return render_template("position_table.html", rows=rows)


@position.route("/position_add", methods=["GET", "POST"])
def position_add():
    if request.method == "POST":
        position_name = request.form["position_id"]

        try:
            db.session.execute(
                text("""
                    INSERT INTO Positions (Position) VALUES
                        (:position_name);
                    """),
                {
                    "position_name": position_name,
                }
            )
            db.session.commit()
            return redirect(url_for("position.position_table"))
        except ProgrammingError as e:
            db.session.rollback()

            error_message = "Ошибка при добавлении."

            return render_template("position_add.html", error_message=error_message)

    return render_template("position_add.html")


@position.route("/position_edit/<int:position_id>", methods=["GET", "POST"])
def position_edit(position_id):
    row = db.session.execute(
        text("""
            SELECT p.ID, p.Position
            FROM Positions p
            WHERE p.ID = :id
            """),
        {"id": position_id}
    ).fetchone()

    error_message = None

    if request.method == "POST":
        position_name = request.form["name"]

        try:
            db.session.execute(
                text("UPDATE Positions SET Position=:p WHERE ID=:id"),
                {"p": position_name, "id": position_id}
            )
            db.session.commit()
            row = db.session.execute(
                text("""
                     SELECT p.ID, p.Position
                     FROM Positions p
                     WHERE p.ID = :id
                     """),
                {"id": position_id}
            ).fetchone()
            error_message = "Запись изменена."
            return render_template("position_edit.html", row=row, error_message=error_message)
        except ProgrammingError as e:
            db.session.rollback()

            error_message = "Ошибка при обновлении записи."
            return render_template("position_edit.html", row=row, error_message=error_message)

    return render_template("position_edit.html", row=row, error_message=error_message)