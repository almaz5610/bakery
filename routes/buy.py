from datetime import date, datetime
from flask import Flask, render_template, request, redirect, url_for, flash, Blueprint
from flask_sqlalchemy import SQLAlchemy
from extensions import db
from sqlalchemy import text
from sqlalchemy.exc import ProgrammingError

buy = Blueprint('buy', __name__)

@buy.route("/buy_table")
def buy_table():
    rows = db.session.execute(
        text("""
            SELECT b.ID, r.Name AS MaterialName, u.Name AS UnitName, b.Quantity, 
                   b.Price, b.Sum, b.Date, w.FullName AS WorkerName
            FROM BuyRawMaterial b
            JOIN RawMaterials r ON b.RawMaterial = r.ID
            JOIN UnitsOfMeasurement u ON b.UnitOfMeasurement = u.ID
            JOIN Workers w ON b.Worker = w.ID
            ORDER BY b.ID ASC 
        """)
    ).fetchall()

    formatted_rows = []
    for row in rows:
        row_dict = dict(row._mapping)
        if row_dict['Date']:
            row_dict['Date'] = datetime.strptime(row_dict['Date'], '%Y-%m-%d')
        formatted_rows.append(row_dict)

    return render_template("buy_table.html", rows=formatted_rows)

@buy.route("/buy_add", methods=["GET", "POST"])
def buy_add():
    if request.method == "POST":
        try:
            raw_id = int(request.form["material_id"])
            unit_id = int(request.form["unit_id"])
            quantity = float(request.form["quantity"])
            price = float(request.form["price"])
            worker_id = int(request.form["worker_id"])

            db.session.execute(
                text("""
                    EXEC SP_InsertBuyRawMaterial 
                        @RawMaterial=:raw_id,
                        @UnitOfMeasurement=:unit_id,
                        @Quantity=:quantity,
                        @Price=:price,
                        @Worker=:worker_id
                """),
                {
                    "raw_id": raw_id,
                    "unit_id": unit_id,
                    "quantity": quantity,
                    "price": price,
                    "worker_id": worker_id
                }
            )

            db.session.commit()
            return redirect(url_for("buy.buy_table"))

        except Exception as e:
            db.session.rollback()

            error_text = str(e)

            if "Недостаточно бюджета для покупки" in error_text:
                error_message = "Недостаточно бюджета для покупки!"
            elif "Количество и цена должны быть больше нуля" in error_text:
                error_message = "Количество и цена должны быть больше нуля!"
            else:
                error_message = "Ошибка при покупке."

            materials = db.session.execute(text("""
                SELECT r.ID, r.Name, r.UnitOfMeasurement
                FROM RawMaterials r
                ORDER BY r.Name ASC
            """)).fetchall()

            units = db.session.execute(text("SELECT ID, Name FROM UnitsOfMeasurement")).fetchall()

            workers = db.session.execute(text("""
                SELECT ID, FullName 
                FROM Workers 
                ORDER BY FullName ASC
            """)).fetchall()

            return render_template(
                "buy_add.html",
                materials=materials,
                units=units,
                workers=workers,
                error_message=error_message
            )

    materials = db.session.execute(text("""
        SELECT r.ID, r.Name, r.UnitOfMeasurement
        FROM RawMaterials r
        ORDER BY r.Name ASC
    """)).fetchall()

    units = db.session.execute(text("SELECT ID, Name FROM UnitsOfMeasurement")).fetchall()

    workers = db.session.execute(text("""
        SELECT ID, FullName 
        FROM Workers 
        ORDER BY FullName ASC
    """)).fetchall()

    return render_template(
        "buy_add.html",
        materials=materials,
        units=units,
        workers=workers
    )


# @buy.route("/buy_add", methods=["GET", "POST"])
# def buy_add():
#     if request.method == "POST":
#         raw_id = int(request.form["material_id"])
#         unit_id = int(request.form["unit_id"])
#         quantity = float(request.form["quantity"])
#         price = float(request.form["price"])
#         worker_id = int(request.form["worker_id"])
#
#         try:
#             db.session.execute(
#                 text("""
#                     EXEC SP_InsertBuyRawMaterial
#                         @RawMaterial=:raw_id,
#                         @UnitOfMeasurement=:unit_id,
#                         @Quantity=:quantity,
#                         @Price=:price,
#                         @Worker=:worker_id
#                     """),
#                 {
#                     "raw_id": raw_id,
#                     "unit_id": unit_id,
#                     "quantity": quantity,
#                     "price": price,
#                     "worker_id": worker_id
#                 }
#             )
#             db.session.commit()
#             return redirect(url_for("buy.buy_table"))
#         except ProgrammingError as e:
#             db.session.rollback()
#
#             error_text = str(e.orig)
#
#             if "Недостаточно бюджета для покупки!" in error_text:
#                 error_message = "Недостаточно бюджета для покупки!"
#             elif "Количество и цена должны быть больше нуля!" in error_text:
#                     error_message = "Количество и цена должны быть больше нуля!"
#             else:
#                 error_message = "Ошибка при покупке."
#
#             materials = db.session.execute(text("""
#                                                 SELECT r.ID,
#                                                        r.Name,
#                                                        r.UnitOfMeasurement
#                                                 FROM RawMaterials r
#                                                 ORDER BY r.Name ASC
#                                                 """)).fetchall()
#             units = db.session.execute(text("SELECT ID, Name FROM UnitsOfMeasurement")).fetchall()
#             workers = db.session.execute(text("SELECT ID, FullName FROM Workers ORDER BY FullName ASC")).fetchall()
#
#             return render_template("buy_add.html", materials=materials, units=units, workers=workers, error_message=error_message)
#
#     materials = db.session.execute(text("""
#                                         SELECT r.ID,
#                                                r.Name,
#                                                r.UnitOfMeasurement
#                                         FROM RawMaterials r
#                                         ORDER BY r.Name ASC
#                                         """)).fetchall()
#     units = db.session.execute(text("SELECT ID, Name FROM UnitsOfMeasurement")).fetchall()
#     workers = db.session.execute(text("SELECT ID, FullName FROM Workers ORDER BY FullName ASC")).fetchall()
#
#     return render_template("buy_add.html", materials=materials, units=units, workers=workers)


# @buy.route("/buy_edit/<int:buy_id>", methods=["GET", "POST"])
# def buy_edit(buy_id):
#     row = db.session.execute(
#         text("""
#             SELECT b.ID, r.Name AS MaterialName, b.Quantity, u.Name AS UnitName,
#                    b.Price, b.Sum, b.Date, w.FullName AS WorkerName
#             FROM BuyRawMaterial b
#             JOIN RawMaterials r ON b.RawMaterial = r.ID
#             JOIN UnitsOfMeasurement u ON b.UnitOfMeasurement = u.ID
#             JOIN Workers w ON b.Worker = w.ID
#             WHERE b.ID = :id
#         """),
#         {"id": buy_id}
#     ).fetchone()
#
#     error_message = None
#
#     if request.method == "POST":
#         quantity = request.form["quantity"]
#         price = request.form["price"]
#
#         try:
#             db.session.execute(
#                 text("UPDATE BuyRawMaterial SET Quantity=:q, Price=:p WHERE ID=:id"),
#                 {"q": quantity, "p": price, "id": buy_id}
#             )
#             db.session.commit()
#             row = db.session.execute(
#                 text("""
#                      SELECT b.ID,
#                             r.Name     AS MaterialName,
#                             b.Quantity,
#                             u.Name     AS UnitName,
#                             b.Price,
#                             b.Sum,
#                             b.Date,
#                             w.FullName AS WorkerName
#                      FROM BuyRawMaterial b
#                               JOIN RawMaterials r ON b.RawMaterial = r.ID
#                               JOIN UnitsOfMeasurement u ON b.UnitOfMeasurement = u.ID
#                               JOIN Workers w ON b.Worker = w.ID
#                      WHERE b.ID = :id
#                      """),
#                 {"id": buy_id}
#             ).fetchone()
#             error_message = "Запись изменена."
#             return render_template("buy_edit.html", row=row, error_message=error_message)
#         except ProgrammingError as e:
#             db.session.rollback()
#
#             error_text = str(e.orig)
#
#             if "Недостаточно бюджета" in error_text:
#                 error_message = "Недостаточно бюджета для обновления!"
#             elif "Недостаточно сырья" in error_text:
#                 error_message = "Недостаточно сырья для обновления!"
#             else:
#                 error_message = "Ошибка при обновлении записи."
#
#             return render_template("buy_edit.html", row=row, error_message=error_message)
#
#     return render_template("buy_edit.html", row=row, error_message=error_message)


# @buy.route("/buy_delete/<int:buy_id>", methods=["POST"])
# def buy_delete(buy_id):
#     try:
#         db.session.execute(
#             text("DELETE FROM BuyRawMaterial WHERE ID = :id"),
#             {"id": buy_id}
#         )
#         db.session.commit()
#         error_message = "Запись удалена!"
#     except ProgrammingError as e:
#         db.session.rollback()
#         error_text = str(e.orig)
#
#         if "отрицательный остаток на складе" in error_text:
#             error_message = "Нельзя удалить запись: появится отрицательный остаток на складе!"
#         else:
#             error_message = "Ошибка при удалении записи."
#
#         rows = db.session.execute(
#             text("""
#                  SELECT b.ID,
#                         r.Name     AS MaterialName,
#                         b.Quantity,
#                         u.Name     AS UnitName,
#                         b.Price,
#                         b.Sum,
#                         b.Date,
#                         w.FullName AS WorkerName
#                  FROM BuyRawMaterial b
#                           JOIN RawMaterials r ON b.RawMaterial = r.ID
#                           JOIN UnitsOfMeasurement u ON b.UnitOfMeasurement = u.ID
#                           JOIN Workers w ON b.Worker = w.ID
#                  ORDER BY b.ID ASC
#                  """)
#         ).fetchall()
#
#         formatted_rows = []
#         for row in rows:
#             row_dict = dict(row._mapping)
#             if row_dict['Date']:
#                 row_dict['Date'] = datetime.strptime(row_dict['Date'], '%Y-%m-%d')
#             formatted_rows.append(row_dict)
#
#         return render_template("buy_table.html", rows=formatted_rows, error_message=error_message)
#
#     return redirect(url_for("buy.buy_table", error_message=error_message))


    # <!--            кнопки изменить-удалить-->
    #         <td>
    #             <a href="{{ url_for('buy.buy_edit', buy_id=row.ID) }}"><button>Изменить</button></a>
    #             <form method="post" action="{{ url_for('buy.buy_delete', buy_id=row.ID) }}" style="display:inline;">
    #                 <button type="submit" onclick="return confirm('Удалить запись?')">Удалить</button>
    #             </form>
    #         </td>

