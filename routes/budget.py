from flask import render_template, Blueprint
from extensions import db
from sqlalchemy import text

budget = Blueprint('budget', __name__)

@budget.route("/budget_table")
def budget_table():
    rows = db.session.execute(
        text("""
             SELECT ID, Budget
             FROM Budget
             """)
    ).fetchall()

    return render_template("budget_table.html", rows=rows)