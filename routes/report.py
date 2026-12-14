import os
from datetime import date, datetime
from flask import Flask, render_template, request, Blueprint, make_response
from extensions import db
from sqlalchemy import text
from xhtml2pdf import pisa
from io import BytesIO
from reportlab.lib.fonts import addMapping
import pdfkit


from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from xhtml2pdf.document import pisaDocument
import logging

# Отключаем лишние логи xhtml2pdf
logging.getLogger("xhtml2pdf").setLevel(logging.ERROR)

report = Blueprint('report', __name__)

current_date = date.today().isoformat()  # '2026-04-04'
current_date_norm = date.today().strftime("%d.%m.%Y")

@report.route("/report_table", methods=['GET'])
def report_table():
    workers = db.session.execute(text("""
                                      SELECT w.ID, w.FullName
                                      FROM Workers w
                                      ORDER BY w.FullName ASC
                                      """)).fetchall()

    if request.method == "GET":
        process = request.args.get('process') or None
        worker_id = request.args.get('worker_id') or None
        date1 = request.args.get('date1') or None
        date2 = request.args.get('date2') or None

        if process == 'BuyRaw':
            rows = db.session.execute(
                text("""
                     SELECT r.Name     AS MaterialName,
                            u.Name     AS UnitName,
                            b.Quantity,
                            b.Price,
                            b.Sum,
                            b.Date,
                            w.FullName AS WorkerName
                     FROM BuyRawMaterial b
                            JOIN RawMaterials r ON b.RawMaterial = r.ID
                            JOIN UnitsOfMeasurement u ON b.UnitOfMeasurement = u.ID
                            JOIN Workers w ON b.Worker = w.ID
                     WHERE (:worker_id IS NULL OR b.Worker =:worker_id)
                       AND (:date1 IS NULL OR [Date] >= :date1)
                       AND (:date2 IS NULL OR [Date] <= :date2)
                     ORDER BY b.ID ASC
                     """),
                {
                    'worker_id': worker_id,
                    'date1': date1,
                    'date2': date2,
                }
            ).fetchall()
            rows = formatting_rows(rows)

            rows2 = db.session.execute(
                text("""
                     SELECT r.Name AS MaterialName,
                            u.Name AS UnitName,
                            SUM(b.Quantity) AS Quantity,
                            SUM(b.Sum) AS Sum
                     FROM BuyRawMaterial b
                            JOIN RawMaterials r ON b.RawMaterial = r.ID
                            JOIN UnitsOfMeasurement u ON b.UnitOfMeasurement = u.ID
                     WHERE (:date1 IS NULL OR [Date] >= :date1)
                       AND (:date2 IS NULL OR [Date] <= :date2)
                     GROUP BY r.Name, u.Name
                     ORDER BY r.Name ASC
                     """),
                {
                    'date1': date1,
                    'date2': date2,
                }
            ).fetchall()

        elif process == 'MakeProduct':
            rows = db.session.execute(
                text("""
                    SELECT m.ID, p.Name AS ProductName, m.Quantity, m.Date, w.FullName AS WorkerName
                    FROM MakeProduct m
                        JOIN Products p ON m.Product = p.ID
                        JOIN Workers w ON m.Worker = w.ID
                    WHERE (:worker_id IS NULL OR m.Worker =:worker_id)
                        AND (:date1 IS NULL OR [Date] >= :date1)
                        AND (:date2 IS NULL OR [Date] <= :date2)
                    ORDER BY m.ID ASC 
                    """),
                {
                    'worker_id': worker_id,
                    'date1': date1,
                    'date2': date2,
                }
            ).fetchall()
            rows = formatting_rows(rows)

            rows2 = db.session.execute(
                text("""
                     SELECT p.Name AS ProductName,
                            SUM(m.Quantity) AS Quantity
                     FROM MakeProduct m
                        JOIN Products p ON m.Product = p.ID
                     WHERE (:date1 IS NULL OR [Date] >= :date1)
                       AND (:date2 IS NULL OR [Date] <= :date2)
                     GROUP BY p.Name
                     ORDER BY p.Name ASC
                     """),
                {
                    'date1': date1,
                    'date2': date2,
                }
            ).fetchall()

        elif process == 'SellProduct':
            rows = db.session.execute(
                text("""
                    SELECT s.ID, p.Name AS ProductName, s.Quantity, s.SelfCost, s.Price, s.[Percent], s.Sum, s.Date, w.FullName AS WorkerName
                    FROM SellProduct s
                        JOIN Products p ON s.Product = p.ID
                        JOIN Workers w ON s.Worker = w.ID
                    WHERE (:worker_id IS NULL OR s.Worker =:worker_id)
                        AND (:date1 IS NULL OR [Date] >= :date1)
                        AND (:date2 IS NULL OR [Date] <= :date2)
                    ORDER BY s.ID ASC 
                    """),
                {
                    'worker_id': worker_id,
                    'date1': date1,
                    'date2': date2,
                }
            ).fetchall()
            rows = formatting_rows(rows)

            rows2 = db.session.execute(
                text("""
                     SELECT p.Name AS ProductName,
                            SUM(s.Quantity) AS Quantity,
                            SUM(s.Sum) AS Sum
                     FROM SellProduct s
                        JOIN Products p ON s.Product = p.ID
                     WHERE (:date1 IS NULL OR [Date] >= :date1)
                       AND (:date2 IS NULL OR [Date] <= :date2)
                     GROUP BY p.Name
                     ORDER BY p.Name ASC
                     """),
                {
                    'date1': date1,
                    'date2': date2,
                }
            ).fetchall()

        else:
            rows = []
            rows2 = []

    return render_template("report_table.html", workers=workers, rows=rows, rows2=rows2, current_date=current_date, selected_process=process, selected_worker=worker_id, selected_date1=date1, selected_date2=date2)

@report.route("/report_pdf")
def report_pdf():
    process = request.args.get('process') or None
    worker_id = request.args.get('worker_id') or None
    date1 = request.args.get('date1') or None
    date2 = request.args.get('date2') or None

    if process == 'BuyRaw':
        rows = db.session.execute(
            text("""
                 SELECT b.ID,
                        r.Name     AS MaterialName,
                        u.Name     AS UnitName,
                        b.Quantity,
                        b.Price,
                        b.Sum,
                        b.Date,
                        w.FullName AS WorkerName
                 FROM BuyRawMaterial b
                          JOIN RawMaterials r ON b.RawMaterial = r.ID
                          JOIN UnitsOfMeasurement u ON b.UnitOfMeasurement = u.ID
                          JOIN Workers w ON b.Worker = w.ID
                 WHERE (:worker_id IS NULL OR b.Worker = :worker_id)
                   AND (:date1 IS NULL OR [Date] >= :date1)
                   AND (:date2 IS NULL OR [Date] <= :date2)
                 ORDER BY b.ID ASC
                 """),
            {
                'worker_id': worker_id,
                'date1': date1,
                'date2': date2,
            }
        ).fetchall()
        rows = formatting_rows(rows)
        proces = 'Покупка сырья'

        rows2 = db.session.execute(
            text("""
                 SELECT r.Name          AS MaterialName,
                        u.Name          AS UnitName,
                        SUM(b.Quantity) AS Quantity,
                        SUM(b.Sum) AS Sum
                 FROM BuyRawMaterial b
                     JOIN RawMaterials r
                 ON b.RawMaterial = r.ID
                     JOIN UnitsOfMeasurement u ON b.UnitOfMeasurement = u.ID
                 WHERE (:date1 IS NULL
                    OR [Date] >= :date1)
                   AND (:date2 IS NULL
                    OR [Date] <= :date2)
                 GROUP BY r.Name, u.Name
                 ORDER BY r.Name ASC
                 """),
            {
                'date1': date1,
                'date2': date2,
            }
        ).fetchall()

    elif process == 'MakeProduct':
        rows = db.session.execute(
            text("""
                 SELECT m.ID, p.Name AS ProductName, m.Quantity, m.Date, w.FullName AS WorkerName
                 FROM MakeProduct m
                          JOIN Products p ON m.Product = p.ID
                          JOIN Workers w ON m.Worker = w.ID
                 WHERE (:worker_id IS NULL OR m.Worker = :worker_id)
                   AND (:date1 IS NULL OR [Date] >= :date1)
                   AND (:date2 IS NULL OR [Date] <= :date2)
                 ORDER BY m.ID ASC
                 """),
            {
                'worker_id': worker_id,
                'date1': date1,
                'date2': date2,
            }
        ).fetchall()
        rows = formatting_rows(rows)
        proces = 'Производство продукции'

        rows2 = db.session.execute(
            text("""
                 SELECT p.Name AS ProductName,
                        SUM(m.Quantity) AS Quantity
                 FROM MakeProduct m
                     JOIN Products p
                 ON m.Product = p.ID
                 WHERE (:date1 IS NULL
                    OR [Date] >= :date1)
                   AND (:date2 IS NULL
                    OR [Date] <= :date2)
                 GROUP BY p.Name
                 ORDER BY p.Name ASC
                 """),
            {
                'date1': date1,
                'date2': date2,
            }
        ).fetchall()

    elif process == 'SellProduct':
        rows = db.session.execute(
            text("""
                 SELECT s.ID,
                        p.Name     AS ProductName,
                        s.Quantity,
                        s.SelfCost,
                        s.Price,
                        s.[Percent],
                        s.Sum,
                        s.Date,
                        w.FullName AS WorkerName
                 FROM SellProduct s
                          JOIN Products p ON s.Product = p.ID
                          JOIN Workers w ON s.Worker = w.ID
                 WHERE (:worker_id IS NULL OR s.Worker = :worker_id)
                   AND (:date1 IS NULL OR [Date] >= :date1)
                   AND (:date2 IS NULL OR [Date] <= :date2)
                 ORDER BY s.ID ASC
                 """),
            {
                'worker_id': worker_id,
                'date1': date1,
                'date2': date2,
            }
        ).fetchall()
        rows = formatting_rows(rows)
        proces = 'Продажа продукции'

        rows2 = db.session.execute(
            text("""
                 SELECT p.Name          AS ProductName,
                        SUM(s.Quantity) AS Quantity,
                        SUM(s.Sum) AS Sum
                 FROM SellProduct s
                     JOIN Products p
                 ON s.Product = p.ID
                 WHERE (:date1 IS NULL
                    OR [Date] >= :date1)
                   AND (:date2 IS NULL
                    OR [Date] <= :date2)
                 GROUP BY p.Name
                 ORDER BY p.Name ASC
                 """),
            {
                'date1': date1,
                'date2': date2,
            }
        ).fetchall()

    else:
        rows = []
        proces = []
        rows2 = []

    # Получаем имя сотрудника
    worker_name = None
    if worker_id:
        worker_data = db.session.execute(
            text("SELECT FullName FROM Workers WHERE ID = :worker_id"),
            {'worker_id': worker_id}
        ).fetchone()
        if worker_data:
            worker_name = worker_data[0]

    date1 = datetime.strptime(date1, '%Y-%m-%d')
    date2 = datetime.strptime(date2, '%Y-%m-%d')

    # Рендерим HTML
    html = render_template(
        "report_pdf.html",
        proces=proces,
        process=process,
        rows=rows,
        rows2=rows2,
        worker_id=worker_id,
        worker_name=worker_name,
        date1=date1,
        date2=date2,
        current_date_norm=current_date_norm
    )

    # 2. Настройка путей (особенно важно для Windows)
    path_to_wkhtmltopdf = r'C:\Program Files\wkhtmltopdf\bin\wkhtmltopdf.exe'  # Пример для Windows
    config = pdfkit.configuration(wkhtmltopdf=path_to_wkhtmltopdf)

    # Опции для корректной работы с кириллицей
    options = {
        'encoding': 'UTF-8',
        'enable-local-file-access': None  # Разрешает доступ к локальным файлам (шрифтам, css)
    }

    # 3. Генерируем PDF в переменную
    try:
        # Используем .from_string() для генерации из HTML-строки
        # Указываем configuration и options
        pdf_file = pdfkit.from_string(html, False, configuration=config, options=options)
    except Exception as e:
        print(f"Ошибка генерации PDF: {e}")
        return "Ошибка при создании PDF", 500

    # 4. Отдаем PDF пользователю
    response = make_response(pdf_file)
    response.headers['Content-Type'] = 'application/pdf'
    response.headers['Content-Disposition'] = f'attachment; filename=Report_{process}_{current_date_norm}.pdf'
    return response


def formatting_rows(rows):
    formatted_rows = []
    for row in rows:
        row_dict = dict(row._mapping)
        if row_dict.get('Date'):
            if isinstance(row_dict['Date'], str):
                row_dict['Date'] = datetime.strptime(row_dict['Date'], '%Y-%m-%d')
        formatted_rows.append(row_dict)
    return formatted_rows
