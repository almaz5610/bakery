from datetime import date, datetime
from logging import exception
import logging

from flask import Flask, render_template, request, redirect, url_for, flash, Blueprint, current_app
from flask_sqlalchemy import SQLAlchemy
from extensions import db
from sqlalchemy import text
from sqlalchemy.exc import ProgrammingError

salary = Blueprint('salary', __name__)

@salary.route("/salary_table")
def salary_table():
    rows = db.session.execute(
        text("""
            SELECT s.ID, w.FullName AS Worker, s.Salary, s.Bonus, s.IsBonus, s.Date
            FROM Salary s
            JOIN Workers w ON s.Worker = w.ID
            ORDER BY s.Date, w.FullName ASC 
        """)
    ).fetchall()

    formatted_rows = []
    for row in rows:
        row_dict = dict(row._mapping)
        if row_dict['Date']:
            row_dict['Date'] = datetime.strptime(row_dict['Date'], '%Y-%m-%d')
        formatted_rows.append(row_dict)

    return render_template("salary_table.html", rows=formatted_rows)


@salary.route("/salary_add", methods=["GET", "POST"])
def salary_add():
    if request.method == "POST":
        workers_data = request.form.get('workers_data', '')

        # Просто собираем список
        result = workers_data.split(',') if workers_data else []

        date = request.form["date"]

        try:
            if not workers_data:
                error_message = "Не выбраны сотрудники!"
                rows = (db.session.execute
                        (text
                         ("""SELECT w.ID, w.FullName AS Worker, w.Salary
                             FROM Workers w
                             ORDER BY w.FullName ASC""")
                         ).fetchall())

                return render_template("salary_add.html", rows=rows, error_message=error_message)
            else:
                # вызываем процедуру
                db.session.execute(
                    text(
                        "EXEC SP_PaySalary :data, :date"),
                    {
                        "data": ', '.join(result),
                        "date": date
                    }
                )
                db.session.commit()
                return redirect(url_for("salary.salary_table"))

        except ProgrammingError as e:
            db.session.rollback()

            error_text = str(e.orig)

            if "Недостаточно бюджета!" in error_text:
                error_message = "Недостаточно бюджета!"
            elif "Не выбраны сотрудники!" in error_text:
                error_message = "Не выбраны сотрудники!"
            elif "Зарплата в этом месяце уже выдана!" in error_text:
                error_message = "Зарплата в этом месяце уже выдана!"
            else:
                error_message = "Ошибка при выдаче зарплаты."

            rows = (db.session.execute
                    (text
                     ("""SELECT w.ID, w.FullName AS Worker, w.Salary FROM Workers w ORDER BY w.FullName ASC""")
                     ).fetchall())

            return render_template("salary_add.html", rows=rows, error_message=error_message)

    rows = db.session.execute(
        text("""
            SELECT w.ID, w.FullName AS Worker, w.Salary
            FROM Workers w
            ORDER BY w.FullName ASC
        """)
    ).fetchall()

    return render_template("salary_add.html", rows=rows)


@salary.route("/get_bonus_data", methods=["POST"])
def get_bonus_data():
    selected_date = request.json.get("date")

    rows = db.session.execute(
        text("""
            SELECT w.ID, w.FullName
            FROM Workers w
        """)
    ).fetchall()

    result = []

    for row in rows:
        worker_id = row.ID

        total_count = db.session.execute(
            text("""
                DECLARE @count INT;
                EXEC SP_GetWorkerCountByID :id, :date, @count OUTPUT;
                SELECT @count as total;
            """),
            {"id": worker_id, "date": selected_date}
        ).fetchone()

        count = total_count.total if total_count else 0
        bonus = count * 500

        result.append({
            "id": worker_id,
            "bonus": bonus
        })

    return {"data": result}

