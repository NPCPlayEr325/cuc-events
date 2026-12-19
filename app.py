import json
import os

from flask import Flask, abort, jsonify, redirect, render_template, request, url_for

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(BASE_DIR, "data")
ACTIVITIES_FILE = os.path.join(DATA_DIR, "activities.json")
SIGNUPS_FILE = os.path.join(DATA_DIR, "signups.json")

app = Flask(__name__)


def load_json(path, default):
    if not os.path.exists(path):
        return default
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def load_activities():
    return load_json(ACTIVITIES_FILE, [])


def load_signups():
    return load_json(SIGNUPS_FILE, [])


def save_signups(signups):
    with open(SIGNUPS_FILE, "w", encoding="utf-8") as f:
        json.dump(signups, f, ensure_ascii=False, indent=2)


def find_activity(activity_id):
    for a in load_activities():
        if a["id"] == activity_id:
            return a
    return None


@app.route("/")
def index():
    q = request.args.get("q", "").strip()
    activities = load_activities()
    if q:
        activities = [
            a for a in activities
            if q in a["title"] or q in a["description"] or q in a["organizer"] or q in a["location"]
        ]
    return render_template("index.html", activities=activities, q=q)


@app.route("/activity/<int:activity_id>")
def activity_detail(activity_id):
    activity = find_activity(activity_id)
    if not activity:
        abort(404)
    signups = [s for s in load_signups() if s["activity_id"] == activity_id]
    return render_template("activity.html", activity=activity, signups=signups)


@app.route("/signup/<int:activity_id>", methods=["GET", "POST"])
def signup(activity_id):
    activity = find_activity(activity_id)
    if not activity:
        abort(404)

    errors = []
    success = request.method == "GET" and request.args.get("ok") == "1"
    form = {"name": "", "student_id": "", "phone": ""}

    if request.method == "POST":
        form["name"] = request.form.get("name", "").strip()
        form["student_id"] = request.form.get("student_id", "").strip()
        form["phone"] = request.form.get("phone", "").strip()

        if not form["name"]:
            errors.append("请填写姓名")
        if not (len(form["student_id"]) == 10 and form["student_id"].isdigit()):
            errors.append("学号需为 10 位数字")
        if not (len(form["phone"]) == 11 and form["phone"].isdigit()):
            errors.append("手机号需为 11 位数字")

        signups = load_signups()
        if any(
            s["activity_id"] == activity_id
            and s["student_id"] == form["student_id"]
            and form["student_id"]
            for s in signups
        ):
            errors.append("该学号已报名过这场活动")

        if not errors:
            signups.append(
                {
                    "activity_id": activity_id,
                    "name": form["name"],
                    "student_id": form["student_id"],
                    "phone": form["phone"],
                }
            )
            save_signups(signups)
            return redirect(url_for("signup", activity_id=activity_id, ok=1))

    return render_template(
        "signup.html",
        activity=activity,
        errors=errors,
        success=success,
        form=form,
    )


@app.route("/api/events")
def api_events():
    return jsonify(load_activities())


@app.errorhandler(404)
def page_not_found(_error):
    return render_template("404.html"), 404


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=False)
