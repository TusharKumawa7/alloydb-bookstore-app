from flask import Flask, render_template, request, jsonify
import sqlite3
import os
import re

app = Flask(__name__)
DB_PATH = os.path.join(os.path.dirname(__file__), "bookstore.db")

SCHEMA = """
Table: books
Columns: id, title, author, genre, price (INR), stock, rating (out of 5), year, language
"""

def init_db():
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("""
        CREATE TABLE IF NOT EXISTS books (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT, author TEXT, genre TEXT,
            price REAL, stock INTEGER, rating REAL,
            year INTEGER, language TEXT
        )
    """)
    c.execute("SELECT COUNT(*) FROM books")
    if c.fetchone()[0] == 0:
        books = [
            ("The Alchemist", "Paulo Coelho", "Fiction", 299, 45, 4.7, 1988, "English"),
            ("Atomic Habits", "James Clear", "Self-Help", 499, 30, 4.8, 2018, "English"),
            ("Sapiens", "Yuval Noah Harari", "History", 599, 20, 4.6, 2011, "English"),
            ("The God of Small Things", "Arundhati Roy", "Fiction", 350, 15, 4.5, 1997, "English"),
            ("Wings of Fire", "A.P.J. Abdul Kalam", "Biography", 275, 60, 4.9, 1999, "English"),
            ("Ikigai", "Héctor García", "Self-Help", 399, 25, 4.4, 2016, "English"),
            ("The Immortals of Meluha", "Amish Tripathi", "Fantasy", 320, 40, 4.3, 2010, "English"),
            ("Harry Potter", "J.K. Rowling", "Fantasy", 450, 35, 4.8, 1997, "English"),
            ("Rich Dad Poor Dad", "Robert Kiyosaki", "Finance", 349, 50, 4.5, 1997, "English"),
            ("A Brief History of Time", "Stephen Hawking", "Science", 525, 12, 4.6, 1988, "English"),
            ("Godan", "Munshi Premchand", "Fiction", 199, 22, 4.7, 1936, "Hindi"),
            ("The Kite Runner", "Khaled Hosseini", "Fiction", 375, 28, 4.7, 2003, "English"),
            ("Zero to One", "Peter Thiel", "Business", 599, 14, 4.4, 2014, "English"),
            ("Deep Work", "Cal Newport", "Self-Help", 449, 20, 4.6, 2016, "English"),
            ("Cosmos", "Carl Sagan", "Science", 550, 10, 4.8, 1980, "English"),
            ("The White Tiger", "Aravind Adiga", "Fiction", 325, 19, 4.2, 2008, "English"),
            ("Thinking Fast and Slow", "Daniel Kahneman", "Psychology", 649, 11, 4.6, 2011, "English"),
            ("The Art of War", "Sun Tzu", "Philosophy", 199, 55, 4.5, 500, "English"),
            ("Ramayana", "Valmiki", "Mythology", 350, 30, 4.9, 0, "Hindi"),
            ("The Subtle Art", "Mark Manson", "Self-Help", 399, 35, 4.3, 2016, "English"),
            ("Mritunjay", "Shivaji Sawant", "Historical", 450, 8, 4.8, 1967, "Hindi"),
            ("Train to Pakistan", "Khushwant Singh", "Historical", 250, 25, 4.5, 1956, "English"),
            ("Rich Dad Poor Dad", "Robert Kiyosaki", "Finance", 349, 50, 4.5, 1997, "English"),
            ("Surely Youre Joking Mr Feynman", "Richard Feynman", "Science", 475, 13, 4.7, 1985, "English"),
            ("The Lean Startup", "Eric Ries", "Business", 499, 16, 4.3, 2011, "English"),
        ]
        c.executemany(
            "INSERT INTO books (title,author,genre,price,stock,rating,year,language) VALUES (?,?,?,?,?,?,?,?)",
            books
        )
        conn.commit()
    conn.close()

def nl_to_sql(question):
    """
    Simulates AlloyDB AI natural language → SQL conversion.
    Uses keyword-based NL parsing to generate SQL queries.
    """
    q = question.lower()

    # Price filters
    price_under = re.search(r'under\s+(\d+)|less\s+than\s+(\d+)|below\s+(\d+)|cheaper\s+than\s+(\d+)', q)
    price_over  = re.search(r'above\s+(\d+)|more\s+than\s+(\d+)|over\s+(\d+)', q)

    # Genre detection
    genres = ["fiction","self-help","science","fantasy","history","biography",
              "business","finance","psychology","philosophy","mythology","historical"]
    detected_genre = next((g for g in genres if g in q), None)

    # Language
    lang = "Hindi" if "hindi" in q else ("English" if "english" in q else None)

    # Rating
    top_rated = any(w in q for w in ["top","best","highest rated","popular","recommended"])
    in_stock   = any(w in q for w in ["available","in stock","stock"])

    # Build SQL
    conditions = []
    if price_under:
        val = next(v for v in price_under.groups() if v)
        conditions.append(f"price < {val}")
    if price_over:
        val = next(v for v in price_over.groups() if v)
        conditions.append(f"price > {val}")
    if detected_genre:
        conditions.append(f"genre LIKE '%{detected_genre.title()}%'")
    if lang:
        conditions.append(f"language = '{lang}'")
    if in_stock:
        conditions.append("stock > 10")

    where = f"WHERE {' AND '.join(conditions)}" if conditions else ""
    order  = "ORDER BY rating DESC" if top_rated or not conditions else "ORDER BY rating DESC"
    limit  = "LIMIT 20"

    # Count queries
    if "how many" in q or "count" in q:
        return f"SELECT COUNT(*) as total_books, genre FROM books {where} GROUP BY genre ORDER BY total_books DESC"

    # Average price
    if "average price" in q or "avg price" in q:
        return f"SELECT genre, ROUND(AVG(price),2) as avg_price FROM books GROUP BY genre ORDER BY avg_price"

    return f"SELECT * FROM books {where} {order} {limit}"

def run_query(sql):
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    c = conn.cursor()
    c.execute(sql)
    rows = [dict(r) for r in c.fetchall()]
    conn.close()
    return rows

@app.route("/")
def index():
    return render_template("index.html")

@app.route("/query", methods=["POST"])
def query():
    data = request.get_json()
    question = data.get("question", "").strip()
    if not question:
        return jsonify({"error": "Please enter a question."}), 400
    try:
        sql = nl_to_sql(question)
        results = run_query(sql)
        return jsonify({"sql": sql, "results": results, "count": len(results)})
    except Exception as e:
        return jsonify({"error": str(e), "sql": ""}), 500

if __name__ == "__main__":
    init_db()
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port, debug=False)
