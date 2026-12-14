from datetime import date, datetime
from flask import Flask, render_template, request, redirect, url_for, flash, Blueprint
from flask_sqlalchemy import SQLAlchemy
from extensions import db
from sqlalchemy import text
from sqlalchemy.exc import ProgrammingError

raw = Blueprint('raw', __name__)

@raw.route("/raw_table")
def raw_table():
    rows = db.session.execute(
        text("""
            SELECT r.ID, r.Name, u.Name AS UnitName, r.Quantity, r.Sum
            FROM RawMaterials r
            JOIN UnitsOfMeasurement u ON r.UnitOfMeasurement = u.ID
            ORDER BY r.Name ASC 
        """)
    ).fetchall()
    return render_template("raw_table.html", rows=rows)


@raw.route("/raw_add", methods=["GET", "POST"])
def raw_add():
    if request.method == "POST":
        raw_name = request.form["material_id"]
        unit_id = int(request.form["unit_id"])

        try:
            db.session.execute(
                text("""
                    INSERT INTO RawMaterials (Name, UnitOfMeasurement, Quantity, Sum) VALUES
                        (:raw_name, :unit_id, 0, 0);
                    """),
                {
                    "raw_name": raw_name,
                    "unit_id": unit_id,
                }
            )
            db.session.commit()
            return redirect(url_for("raw.raw_table"))
        except ProgrammingError as e:
            db.session.rollback()

            error_message = "Ошибка при добавлении."

            units = db.session.execute(text("SELECT ID, Name FROM UnitsOfMeasurement")).fetchall()

            return render_template("raw_add.html", units=units, error_message=error_message)

    units = db.session.execute(text("SELECT ID, Name FROM UnitsOfMeasurement")).fetchall()

    return render_template("raw_add.html", units=units)


@raw.route("/raw_edit/<int:raw_id>", methods=["GET", "POST"])
def raw_edit(raw_id):
    row = db.session.execute(
        text("""
            SELECT r.ID, r.Name, r.UnitOfMeasurement, u.Name AS UnitName, r.Quantity, r.Sum
            FROM RawMaterials r
            JOIN UnitsOfMeasurement u ON r.UnitOfMeasurement = u.ID
            WHERE r.ID = :id
            """),
        {"id": raw_id}
    ).fetchone()

    error_message = None

    if request.method == "POST":
        name = request.form["name"]
        unit = request.form["unit"]

        try:
            db.session.execute(
                text("UPDATE RawMaterials SET Name=:n, UnitOfMeasurement=:u WHERE ID=:id"),
                {"n": name, "u": unit, "id": raw_id}
            )
            db.session.commit()
            row = db.session.execute(
                text("""
                     SELECT r.ID, r.Name, u.Name AS UnitName, r.Quantity, r.Sum
                     FROM RawMaterials r
                     JOIN UnitsOfMeasurement u ON r.UnitOfMeasurement = u.ID
                     WHERE r.ID = :id
                     """),
                {"id": raw_id}
            ).fetchone()
            error_message = "Запись изменена."
            units = db.session.execute(text("SELECT ID, Name FROM UnitsOfMeasurement")).fetchall()
            return render_template("raw_edit.html", row=row, units=units, error_message=error_message)
        except ProgrammingError as e:
            db.session.rollback()

            error_message = "Ошибка при обновлении записи."
            units = db.session.execute(text("SELECT ID, Name FROM UnitsOfMeasurement")).fetchall()
            return render_template("raw_edit.html", row=row, units=units, error_message=error_message)

    units = db.session.execute(text("SELECT ID, Name FROM UnitsOfMeasurement")).fetchall()

    return render_template("raw_edit.html", row=row, units=units, error_message=error_message)