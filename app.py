from flask import Flask, jsonify, request

from brain import AISLE_ORDER, make_shopping_list

# static_folder: where the web page lives. static_url_path="" serves it from the top of the site.
app = Flask(__name__, static_folder="static", static_url_path="")


@app.get("/")
def home():
    """When the browser asks for the main page, send index.html."""
    return app.send_static_file("index.html")


@app.post("/api/list")
def api_list():
    """The page sends {"meals": "..."}; we answer with the shopping list as JSON."""
    body = request.get_json(silent=True) or {}
    meals = str(body.get("meals", "")).strip()

    if not meals:
        return jsonify(error="Type at least one meal."), 400
    if len(meals) > 1000:  # protects your wallet from huge requests
        return jsonify(error="Keep it under 1000 characters."), 400

    try:
        shopping = make_shopping_list(meals)
    except Exception as error:
        print("Claude request failed:", error)  # shows in the terminal, for you
        return jsonify(error="Couldn't make a list right now. Check the terminal."), 502

    return jsonify(
        aisles=AISLE_ORDER,
        items=[item.model_dump() for item in shopping.items],
        already_have=shopping.already_have,
    )


if __name__ == "__main__":
    # 127.0.0.1 = only this Mac can reach it. Port 8000, because macOS uses 5000 for AirPlay.
    app.run(host="127.0.0.1", port=8000, debug=True)
