from datetime import date, datetime
from flask import Flask, render_template, request, redirect, url_for, flash, Blueprint
from flask_sqlalchemy import SQLAlchemy
from extensions import db
from sqlalchemy import text
from sqlalchemy.exc import ProgrammingError

credit = Blueprint('credit', __name__)

@credit.route("/credit_table")
def credit_table():
    rows = db.session.execute(
        text("""
            SELECT c.ID, c.Name, c.Sum, c.InterestRate, c.DurationMonth, c.Total, c.PayPerMonth, c.Remained, c.Date1, c.Date2, c.Status
            FROM Credit c
        """)
    ).fetchall()

    formatted_rows = []
    for row in rows:
        row_dict = dict(row._mapping)
        if row_dict['Date1']:
            row_dict['Date1'] = datetime.strptime(row_dict['Date1'], '%Y-%m-%d')
            row_dict['Date2'] = datetime.strptime(row_dict['Date2'], '%Y-%m-%d')
        formatted_rows.append(row_dict)

    return render_template("credit_table.html", rows=formatted_rows)


@credit.route("/credit_add", methods=["GET", "POST"])
def credit_add():
    if request.method == "POST":
        name = (request.form["name"])
        sum = float(request.form["sum"])
        interestRate = float(request.form["interestRate"])
        durationMonth = int(request.form["durationMonth"])
        total = float(request.form["total"])
        payPerMonth = float(request.form["payPerMonth"])

        try:
            db.session.execute(
                text("""
                    EXEC SP_InsertCredit
                        @Name=:name,
                        @Sum=:sum,
                        @InterestRate=:interestRate,
                        @DurationMonth=:durationMonth,
                        @Total=:total,
                        @PayPerMonth=:payPerMonth
                    """),
                {
                    "name": name,
                    "sum": sum,
                    "interestRate": interestRate,
                    "durationMonth": durationMonth,
                    "total": total,
                    "payPerMonth": payPerMonth
                }
            )
            db.session.commit()
            return redirect(url_for("credit.credit_table"))
        except ProgrammingError as e:
            db.session.rollback()

            error_text = str(e.orig)

            if "Имя не может быть пустым!" in error_text:
                error_message = "Имя не может быть пустым!"
            elif "Сумма, процентная ставка, длительность(мес.) должны быть положительными" in error_text:
                error_message = "Сумма, процентная ставка, длительность(мес.) должны быть положительными"
            else:
                error_message = "Ошибка при взятии кредита."

            return render_template("credit_add.html", error_message=error_message)

    return render_template("credit_add.html")

@credit.route("/credit_schedule_table/<int:credit_id>")
def credit_schedule_table(credit_id):
    rows = db.session.execute(
        text("""
            SELECT cs.ID, cs.Credit, c.Name as CreditName, cs.Pay, cs.MonthNumber, cs.Date1, cs.Date2, cs.Date3, cs.Status
            FROM CreditSchedule cs
                JOIN Credit c ON cs.Credit = c.ID
            WHERE cs.Credit = :id
        """),
        {"id": credit_id}
    ).fetchall()

    formatted_rows = []
    for row in rows:
        row_dict = dict(row._mapping)
        if row_dict['Date1']:
            row_dict['Date1'] = datetime.strptime(row_dict['Date1'], '%Y-%m-%d')
        if row_dict['Date2']:
            row_dict['Date2'] = datetime.strptime(row_dict['Date2'], '%Y-%m-%d')
        if row_dict['Date3']:
            row_dict['Date3'] = datetime.strptime(row_dict['Date3'], '%Y-%m-%d')
        formatted_rows.append(row_dict)
    error_message = request.args.get('error_message')
    return render_template("credit_schedule_table.html", rows=formatted_rows, error_message=error_message)


@credit.route("/credit_schedule_pay", methods=["POST"])
def credit_schedule_pay():
    if request.method == "POST":
        credit_id = int(request.form["credit_id"])
        credit_schedule_id = int(request.form["credit_schedule_id"])

        try:
            db.session.execute(
                text("""
                    EXEC SP_UpdateCreditSchedule
                        @CreditScheduleID=:credit_schedule_id
                """),
                {
                    "credit_schedule_id": credit_schedule_id
                }
            )
            db.session.commit()
            return redirect(url_for("credit.credit_schedule_table", credit_id=credit_id))
        except ProgrammingError as e:
            db.session.rollback()

            error_text = str(e.orig)

            if "Ошибка выбора ID!" in error_text:
                error_message = "Ошибка выбора ID!"
            elif "Недостаточно бюджета!" in error_text:
                error_message = "Недостаточно бюджета!"
            else:
                error_message = "Ошибка при оплате."

            return redirect(url_for('credit.credit_schedule_table', credit_id=credit_id, error_message=error_message))
