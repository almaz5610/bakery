from datetime import date, datetime
from flask import Flask, render_template, request, redirect, url_for, flash, Blueprint
from flask_sqlalchemy import SQLAlchemy
from extensions import db
from sqlalchemy import text
from sqlalchemy.exc import ProgrammingError

sell = Blueprint('sell', __name__)

@sell.route("/sell_table")
def sell_table():
    rows = db.session.execute(
        text("""
            SELECT s.ID, p.Name AS ProductName, s.Quantity, s.SelfCost, s.Price, s.[Percent], s.Sum, s.Date, w.FullName AS WorkerName
            FROM SellProduct s
                JOIN Products p ON s.Product = p.ID
                JOIN Workers w ON s.Worker = w.ID
            ORDER BY s.ID ASC 
        """)
    ).fetchall()

    formatted_rows = []
    for row in rows:
        row_dict = dict(row._mapping)
        if row_dict['Date']:
            row_dict['Date'] = datetime.strptime(row_dict['Date'], '%Y-%m-%d')
        formatted_rows.append(row_dict)

    return render_template("sell_table.html", rows=formatted_rows)


@sell.route("/sell_add", methods=["GET", "POST"])
def sell_add():
    if request.method == "POST":
        product_id = int(request.form["product_id"])
        quantity = float(request.form["quantity"])
        percent = float(request.form["percent"])
        worker_id = int(request.form["worker_id"])

        try:
            db.session.execute(
                text("""
                    EXEC SP_InsertSellProduct
                        @Product=:product_id,
                        @Quantity=:quantity,
                        @Percent=:percent,
                        @Worker=:worker_id
                    """),
                {
                    "product_id": product_id,
                    "quantity": quantity,
                    "percent": percent,
                    "worker_id": worker_id
                }
            )
            db.session.commit()
            return redirect(url_for("sell.sell_table"))
        except ProgrammingError as e:
            db.session.rollback()

            error_text = str(e.orig)

            if "Количество, процент должны быть положительными!" in error_text:
                error_message = "Количество, процент должны быть положительными!"
            elif "Недостаточно продукции!" in error_text:
                error_message = "Недостаточно продукции!"
            elif "Ошибка входных данных! (Продукт, Сотрудник)" in error_text:
                error_message = "Ошибка входных данных! (Продукт, Сотрудник)"
            else:
                error_message = "Ошибка при продаже."

            products = db.session.execute(text("SELECT ID, Name, Price FROM Products ORDER BY Name ASC")).fetchall()
            workers = db.session.execute(text("SELECT ID, FullName FROM Workers ORDER BY FullName ASC")).fetchall()

            return render_template("sell_add.html", products=products, workers=workers, error_message=error_message)

    products = db.session.execute(text("SELECT ID, Name, Price FROM Products ORDER BY Name ASC")).fetchall()
    workers = db.session.execute(text("SELECT ID, FullName FROM Workers ORDER BY FullName ASC")).fetchall()

    return render_template("sell_add.html", products=products, workers=workers)

