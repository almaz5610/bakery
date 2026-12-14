from datetime import date, datetime
from flask import Flask, render_template, request, redirect, url_for, flash, Blueprint
from flask_sqlalchemy import SQLAlchemy
from extensions import db
from sqlalchemy import text
from sqlalchemy.exc import ProgrammingError

make = Blueprint('make', __name__)

@make.route("/make_table")
def make_table():
    rows = db.session.execute(
        text("""
            SELECT m.ID, p.Name AS ProductName, m.Quantity, m.Date, w.FullName AS WorkerName
            FROM MakeProduct m
            JOIN Products p ON m.Product = p.ID
            JOIN Workers w ON m.Worker = w.ID
            ORDER BY m.ID ASC 
        """)
    ).fetchall()

    formatted_rows = []
    for row in rows:
        row_dict = dict(row._mapping)
        if row_dict['Date']:
            row_dict['Date'] = datetime.strptime(row_dict['Date'], '%Y-%m-%d')
        formatted_rows.append(row_dict)

    return render_template("make_table.html", rows=formatted_rows)


@make.route("/make_add", methods=["GET", "POST"])
def make_add():
    if request.method == "POST":
        product_id = int(request.form["product_id"])
        quantity = float(request.form["quantity"])
        worker_id = int(request.form["worker_id"])

        try:
            db.session.execute(
                text("""
                    EXEC SP_InsertMakeProduct
                        @Product=:product_id,
                        @Quantity=:quantity,
                        @Worker=:worker_id
                    """),
                {
                    "product_id": product_id,
                    "quantity": quantity,
                    "worker_id": worker_id
                }
            )
            db.session.commit()
            return redirect(url_for("make.make_table"))
        except ProgrammingError as e:
            db.session.rollback()

            error_text = str(e.orig)

            if "Количество должно быть больше нуля!" in error_text:
                error_message = "Количество должно быть больше нуля!"
            elif "Недостаточно сырья!" in error_text:
                error_message = "Недостаточно сырья!"
            else:
                error_message = "Ошибка при производстве."

            products = db.session.execute(text("SELECT ID, Name FROM Products ORDER BY Name ASC")).fetchall()
            workers = db.session.execute(text("SELECT ID, FullName FROM Workers ORDER BY FullName ASC")).fetchall()

            return render_template("make_add.html", products=products, workers=workers, error_message=error_message)

    products = db.session.execute(text("SELECT ID, Name FROM Products ORDER BY Name ASC")).fetchall()
    workers = db.session.execute(text("SELECT ID, FullName FROM Workers ORDER BY FullName ASC")).fetchall()

    return render_template("make_add.html", products=products, workers=workers)

