
from flask import Flask, render_template, request
from txnengine import Database, Isolation, TransactionAborted, total

app = Flask(__name__)

@app.route("/", methods=["GET", "POST"])
def home():
    results = None
    selected_mode = "SERIALIZABLE"

    if request.method == "POST":
        selected_mode = request.form["isolation"]
        mode = Isolation(selected_mode)

        db = Database({"X": 100, "Y": 100}, mode)
        before = db.latest()

        t1, t2 = db.begin(), db.begin()

        x1, y1 = t1.read("X"), t1.read("Y")
        x2, y2 = t2.read("X"), t2.read("Y")

        t1.write("X", x1 - 150)
        t2.write("Y", y2 - 150)

        logs = []

        for name, tx in [("Transaction 1", t1), ("Transaction 2", t2)]:
            try:
                tx.commit()
                logs.append((name, "COMMITTED"))
            except TransactionAborted as e:
                logs.append((name, f"ABORTED: {e}"))

        results = {
            "before": before,
            "after": db.latest(),
            "total": total(db),
            "logs": logs
        }

    return render_template(
        "index.html",
        results=results,
        selected_mode=selected_mode
    )

if __name__ == "__main__":
    app.run(debug=True)

