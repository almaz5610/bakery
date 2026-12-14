from flask import Flask, render_template

from extensions import db
from routes.budget import budget
from routes.raw import raw
from routes.buy import buy
from routes.product import product
from routes.make import make
from routes.ingredient import ingredient
from routes.sell import sell
from routes.position import position
from routes.worker import worker
from routes.salary import salary
from routes.credit import credit
from routes.report import report


app = Flask(__name__)
app.secret_key = "supersecretkey123"

mysql = "mssql+pyodbc://@DESKTOP-Q1T4AH4/Bakery?driver=SQL+Server&trusted_connection=yes"

app.config['SQLALCHEMY_DATABASE_URI'] = mysql
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

db.init_app(app)   # ← ВАЖНО
# db = SQLAlchemy(app)

app.register_blueprint(budget)
app.register_blueprint(raw)
app.register_blueprint(buy)
app.register_blueprint(product)
app.register_blueprint(make)
app.register_blueprint(ingredient)
app.register_blueprint(sell)
app.register_blueprint(position)
app.register_blueprint(worker)
app.register_blueprint(salary)
app.register_blueprint(credit)
app.register_blueprint(report)


@app.route("/")
@app.route("/index")
def index():
    return render_template('index.html')


if __name__ == "__main__":
    app.run(debug=True)

