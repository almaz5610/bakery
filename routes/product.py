from datetime import date, datetime
from flask import Flask, render_template, request, redirect, url_for, flash, Blueprint
from flask_sqlalchemy import SQLAlchemy
from extensions import db
from sqlalchemy import text
from sqlalchemy.exc import ProgrammingError

product = Blueprint('product', __name__)

@product.route("/product_table")
def product_table():
    rows = db.session.execute(
        text("""
            SELECT p.ID, p.Name, u.Name AS UnitName, p.Quantity, p.Price, p.Sum
            FROM Products p
            JOIN UnitsOfMeasurement u ON p.UnitOfMeasurement = u.ID
            ORDER BY p.Name ASC 
        """)
    ).fetchall()
    return render_template("product_table.html", rows=rows)


@product.route("/product_add", methods=["GET", "POST"])
def product_add():
    if request.method == "POST":
        product_name = request.form["material_id"]
        unit_id = int(request.form["unit_id"])

        try:
            db.session.execute(
                text("""
                    INSERT INTO Products (Name, UnitOfMeasurement, Quantity, Price, Sum) VALUES
                        (:product_name, :unit_id, 0, 0, 0);
                    """),
                {
                    "product_name": product_name,
                    "unit_id": unit_id,
                }
            )
            db.session.commit()
            return redirect(url_for("product.product_table"))
        except ProgrammingError as e:
            db.session.rollback()

            error_message = "Ошибка при добавлении."

            units = db.session.execute(text("SELECT ID, Name FROM UnitsOfMeasurement")).fetchall()

            return render_template("product_add.html", units=units, error_message=error_message)

    units = db.session.execute(text("SELECT ID, Name FROM UnitsOfMeasurement")).fetchall()

    return render_template("product_add.html", units=units)


@product.route("/product_edit/<int:product_id>", methods=["GET", "POST"])
def product_edit(product_id):
    row = db.session.execute(
        text("""
            SELECT p.ID, p.Name, p.UnitOfMeasurement, u.Name AS UnitName, p.Quantity, p.Price, p.Sum
            FROM Products p
            JOIN UnitsOfMeasurement u ON p.UnitOfMeasurement = u.ID
            WHERE p.ID = :id
            """),
        {"id": product_id}
    ).fetchone()

    error_message = None

    if request.method == "POST":
        name = request.form["name"]
        unit = request.form["unit"]

        try:
            db.session.execute(
                text("UPDATE Products SET Name=:n, UnitOfMeasurement=:u WHERE ID=:id"),
                {"n": name, "u": unit, "id": product_id}
            )
            db.session.commit()
            row = db.session.execute(
                text("""
                     SELECT p.ID, p.Name, u.Name AS UnitName, p.Quantity, p.Price, p.Sum
                     FROM Products p
                     JOIN UnitsOfMeasurement u ON p.UnitOfMeasurement = u.ID
                     WHERE p.ID = :id
                     """),
                {"id": product_id}
            ).fetchone()
            error_message = "Запись изменена."
            units = db.session.execute(text("SELECT ID, Name FROM UnitsOfMeasurement")).fetchall()
            return render_template("product_edit.html", row=row, units=units, error_message=error_message)
        except ProgrammingError as e:
            db.session.rollback()

            error_message = "Ошибка при обновлении записи."
            units = db.session.execute(text("SELECT ID, Name FROM UnitsOfMeasurement")).fetchall()
            return render_template("product_edit.html", row=row, units=units, error_message=error_message)

    units = db.session.execute(text("SELECT ID, Name FROM UnitsOfMeasurement")).fetchall()

    return render_template("product_edit.html", row=row, units=units, error_message=error_message)