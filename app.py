from flask import Flask, render_template

app = Flask(__name__)

@app.route("/")
def index():
    return render_template("index.html")

@app.route("/fighters")
def fighters():
    return render_template("fighters.html", fighters=[])

if __name__ == "__main__":
    app.run()
