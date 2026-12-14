from datetime import date, datetime
from flask import Flask, render_template, request, redirect, url_for, flash, Blueprint
from flask_sqlalchemy import SQLAlchemy
from extensions import db
from sqlalchemy import text
from sqlalchemy.exc import ProgrammingError

ingredient = Blueprint('ingredient', __name__)

@ingredient.route("/ingredient_table")
def ingredient_table():
    product_id = request.args.get("product_id", type=int)

    products = db.session.execute(text("""
                                       SELECT ID, Name
                                       FROM Products
                                       ORDER BY Name
                                       """)).fetchall()

    if product_id:
        rows = db.session.execute(text("""
                                       SELECT i.ID, p.Name AS ProductName, r.Name AS RawName, i.Quantity
                                       FROM Ingredients i
                                                JOIN Products p ON i.Product = p.ID
                                                JOIN RawMaterials r ON i.RawMaterial = r.ID
                                       WHERE p.ID = :product_id
                                       ORDER BY r.Name
                                       """), {"product_id": product_id}).fetchall()
    else:
        rows = db.session.execute(text("""
                                       SELECT i.ID, p.Name AS ProductName, r.Name AS RawName, i.Quantity
                                       FROM Ingredients i
                                                JOIN Products p ON i.Product = p.ID
                                                JOIN RawMaterials r ON i.RawMaterial = r.ID
                                       ORDER BY p.Name
                                       """)).fetchall()

    return render_template("ingredient_table.html", rows=rows, products=products, selected_product=product_id)


@ingredient.route("/ingredient_add", methods=["GET", "POST"])
def ingredient_add():
    if request.method == "POST":
        product_id = request.form["product_id"]
        raw_id = request.form["raw_id"]
        quantity = float(request.form["quantity"])

        try:
            db.session.execute(
                text("""
                    EXEC SP_InsertIngredient
                    @ProductID=:product_id,
                    @RawID=:raw_id,
                    @Quantity=:quantity
                    """),
                {
                    "product_id": product_id,
                    "raw_id": raw_id,
                    "quantity": quantity,
                }
            )
            db.session.commit()
            return redirect(url_for("ingredient.ingredient_table"))
        except ProgrammingError as e:
            db.session.rollback()

            error_text = str(e.orig)

            if "Количество должно быть больше нуля!" in error_text:
                error_message = "Количество должно быть больше нуля!"
            else:
                error_message = "Ошибка при добавлении."

            products = db.session.execute(text("SELECT ID, Name FROM Products ORDER BY Name")).fetchall()
            raws = db.session.execute(text("SELECT ID, Name FROM RawMaterials ORDER BY Name")).fetchall()

            return render_template("ingredient_add.html", products=products, raws=raws, error_message=error_message)

    products = db.session.execute(text("SELECT ID, Name FROM Products ORDER BY Name")).fetchall()
    raws = db.session.execute(text("SELECT ID, Name FROM RawMaterials ORDER BY Name")).fetchall()

    return render_template("ingredient_add.html", products=products, raws=raws)


@ingredient.route("/ingredient_edit/<int:ingredient_id>", methods=["GET", "POST"])
def ingredient_edit(ingredient_id):
    row = db.session.execute(
        text("""
            SELECT i.ID, i.Product, p.Name AS ProductName, i.RawMaterial, r.Name AS RawName, i.Quantity
            FROM Ingredients i
                JOIN Products p ON i.Product = p.ID
                JOIN RawMaterials r ON i.RawMaterial = r.ID
            WHERE i.ID = :id
        """),
        {"id": ingredient_id}
    ).fetchone()

    error_message = None

    if request.method == "POST":
        ingredient_id = ingredient_id
        quantity = request.form["quantity"]

        try:
            db.session.execute(
                text("""
                    EXEC SP_UpdateIngredient
                    @ID=:ingredient_id,
                    @Quantity=:quantity
                    """),
                {
                    "ingredient_id": ingredient_id,
                    "quantity": quantity,
                }
            )
            db.session.commit()
            row = db.session.execute(
                text("""
                     SELECT i.ID,
                            i.Product,
                            p.Name AS ProductName,
                            i.RawMaterial,
                            r.Name AS RawName,
                            i.Quantity
                     FROM Ingredients i
                            JOIN Products p ON i.Product = p.ID
                            JOIN RawMaterials r ON i.RawMaterial = r.ID
                     WHERE i.ID = :id
                     """),
                {"id": ingredient_id}
            ).fetchone()
            error_message = "Запись изменена."

            products = db.session.execute(text("SELECT ID, Name FROM Products ORDER BY Name ASC")).fetchall()
            raws = db.session.execute(text("SELECT ID, Name FROM RawMaterials ORDER BY Name ASC")).fetchall()

            return render_template("ingredient_edit.html", row=row, products=products, raws=raws, error_message=error_message)
        except ProgrammingError as e:
            db.session.rollback()

            error_text = str(e.orig)

            if "Количество должно быть больше нуля!" in error_text:
                error_message = "Количество должно быть больше нуля!"
            else:
                error_message = "Ошибка при обновлении записи."

            products = db.session.execute(text("SELECT ID, Name FROM Products ORDER BY Name ASC")).fetchall()
            raws = db.session.execute(text("SELECT ID, Name FROM RawMaterials ORDER BY Name ASC")).fetchall()

            return render_template("ingredient_edit.html", row=row, products=products, raws=raws, error_message=error_message)

    products = db.session.execute(text("SELECT ID, Name FROM Products ORDER BY Name ASC")).fetchall()
    raws = db.session.execute(text("SELECT ID, Name FROM RawMaterials ORDER BY Name ASC")).fetchall()

    return render_template("ingredient_edit.html", row=row, products=products, raws=raws, error_message=error_message)


@ingredient.route("/ingredient_delete/<int:ingredient_id>", methods=["POST"])
def ingredient_delete(ingredient_id):
    try:
        db.session.execute(
            text("DELETE FROM Ingredients WHERE ID = :id"),
            {"id": ingredient_id}
        )
        db.session.commit()
        error_message = "Запись удалена!"
    except ProgrammingError as e:
        db.session.rollback()
        error_text = str(e.orig)

        if error_text:
            error_message = "Ошибка при удалении записи."

        rows = db.session.execute(
            text("""
                 SELECT i.ID, p.Name AS ProductName, r.Name AS RawName, i.Quantity
                 FROM Ingredients i
                          JOIN Products p ON i.Product = p.ID
                          JOIN RawMaterials r ON i.RawMaterial = r.ID
                 ORDER BY p.Name ASC, r.Name ASC
                 """)
        ).fetchall()

        return render_template("ingredient_table.html", rows=rows, error_message=error_message)

    return redirect(url_for("ingredient.ingredient_table", error_message=error_message))

