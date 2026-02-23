import json
from datetime import date, datetime, timedelta

from flask import Flask, flash, redirect, render_template, url_for
from flask_login import LoginManager, current_user, login_required, login_user, logout_user

from config import Config
from forms import (
    AuthorityLogForm,
    AwarenessLogForm,
    LoginForm,
    NetworkLogForm,
    OnboardingForm,
    PhysicalLogForm,
    RegisterForm,
    RevenueLogForm,
)
from models import AuthorityLog, AwarenessLog, NetworkLog, PhysicalLog, RevenueLog, User, db


app = Flask(__name__)
app.config.from_object(Config)
db.init_app(app)

login_manager = LoginManager(app)
login_manager.login_view = "login"


@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))


def calculate_physical_score(user: User):
    latest = PhysicalLog.query.filter_by(user_id=user.id).order_by(PhysicalLog.created_at.desc()).first()
    if not latest:
        return 0

    glucose_score = 100 if latest.glucose <= 100 else max(0, 100 - (latest.glucose - 100) * 1.5)
    calories_target = user.target_calorie_min <= latest.calories <= user.target_calorie_max
    calories_score = 100 if calories_target else 60
    steps_score = min(100, latest.steps / 100)
    workout_score = 100 if latest.workout_completed else 50
    medication_score = 100 if latest.medication_taken else 60
    return round((glucose_score + calories_score + steps_score + workout_score + medication_score) / 5, 1)


def calculate_revenue_score(user: User):
    logs = RevenueLog.query.filter_by(user_id=user.id).order_by(RevenueLog.created_at.desc()).limit(30).all()
    if not logs:
        return 0

    total_income = sum(log.income for log in logs)
    total_expense = sum(log.expense for log in logs)
    if total_income <= 0:
        return 10

    savings_percent = max(0, ((total_income - total_expense) / total_income) * 100)
    target_score = min(100, (savings_percent / max(user.savings_goal_percent, 1)) * 100)
    emergency_fund_progress = min(100, (total_income - total_expense) / max(total_expense, 1) * 100)
    return round((target_score * 0.7) + (emergency_fund_progress * 0.3), 1)


def calculate_authority_score(user: User):
    latest = AuthorityLog.query.filter_by(user_id=user.id).order_by(AuthorityLog.created_at.desc()).first()
    if not latest:
        return 0
    hours_score = min(100, latest.learning_hours / 3 * 100)
    content_score = 100 if latest.content_posted else 50
    return round((hours_score * 0.7) + (content_score * 0.3), 1)


def calculate_network_score(user: User):
    week_ago = datetime.utcnow() - timedelta(days=7)
    logs = NetworkLog.query.filter(NetworkLog.user_id == user.id, NetworkLog.created_at >= week_ago).all()
    if not logs:
        return 0
    count_score = min(100, len(logs) * 20)
    collab_score = sum(1 for log in logs if log.collaboration) / len(logs) * 100
    return round((count_score * 0.6) + (collab_score * 0.4), 1)


def calculate_awareness_score(user: User):
    latest = AwarenessLog.query.filter_by(user_id=user.id).order_by(AwarenessLog.created_at.desc()).first()
    if not latest:
        return 0
    return float(latest.reflection_score)


def calculate_momentum_scores(user: User):
    scores = {
        "Physical": calculate_physical_score(user),
        "Revenue": calculate_revenue_score(user),
        "Authority": calculate_authority_score(user),
        "Network": calculate_network_score(user),
        "Awareness": calculate_awareness_score(user),
    }
    weighted = (
        scores["Physical"] * 0.30
        + scores["Revenue"] * 0.30
        + scores["Authority"] * 0.15
        + scores["Network"] * 0.15
        + scores["Awareness"] * 0.10
    )
    momentum = round(weighted, 1)
    if momentum < 40:
        mode = "Drag"
    elif momentum < 70:
        mode = "Stability"
    else:
        mode = "Acceleration"
    return scores, momentum, mode


def get_weekly_trend(user: User):
    labels = []
    values = []
    for i in range(6, -1, -1):
        day = datetime.utcnow().date() - timedelta(days=i)
        labels.append(day.strftime("%a"))

        physical = PhysicalLog.query.filter(PhysicalLog.user_id == user.id, db.func.date(PhysicalLog.created_at) == day).order_by(PhysicalLog.created_at.desc()).first()
        authority = AuthorityLog.query.filter(AuthorityLog.user_id == user.id, db.func.date(AuthorityLog.created_at) == day).order_by(AuthorityLog.created_at.desc()).first()
        awareness = AwarenessLog.query.filter(AwarenessLog.user_id == user.id, db.func.date(AwarenessLog.created_at) == day).order_by(AwarenessLog.created_at.desc()).first()
        revenue = RevenueLog.query.filter(RevenueLog.user_id == user.id, db.func.date(RevenueLog.created_at) == day).all()
        network = NetworkLog.query.filter(NetworkLog.user_id == user.id, db.func.date(NetworkLog.created_at) == day).all()

        p = 0 if not physical else (100 if physical.glucose <= 110 else 70)
        a = 0 if not authority else min(100, authority.learning_hours / 2 * 100)
        aw = 0 if not awareness else awareness.reflection_score
        r = 0 if not revenue else min(100, sum(log.income for log in revenue) / max(sum(log.expense for log in revenue), 1) * 50)
        n = 0 if not network else min(100, len(network) * 25)
        values.append(round((p * 0.3 + r * 0.3 + a * 0.15 + n * 0.15 + aw * 0.1), 1))

    return {"labels": labels, "values": values}


@app.route("/")
def index():
    if current_user.is_authenticated:
        return redirect(url_for("dashboard"))
    return render_template("landing.html")


@app.route("/register", methods=["GET", "POST"])
def register():
    if current_user.is_authenticated:
        return redirect(url_for("dashboard"))
    form = RegisterForm()
    if form.validate_on_submit():
        existing = User.query.filter_by(email=form.email.data.lower()).first()
        if existing:
            flash("Email already registered.", "danger")
            return redirect(url_for("register"))

        user = User(email=form.email.data.lower())
        user.set_password(form.password.data)
        db.session.add(user)
        db.session.commit()
        login_user(user)
        return redirect(url_for("onboarding"))
    return render_template("register.html", form=form)


@app.route("/login", methods=["GET", "POST"])
def login():
    if current_user.is_authenticated:
        return redirect(url_for("dashboard"))
    form = LoginForm()
    if form.validate_on_submit():
        user = User.query.filter_by(email=form.email.data.lower()).first()
        if user and user.check_password(form.password.data):
            login_user(user)
            if not PhysicalLog.query.filter_by(user_id=user.id).first():
                return redirect(url_for("onboarding"))
            return redirect(url_for("dashboard"))
        flash("Invalid credentials.", "danger")
    return render_template("login.html", form=form)


@app.route("/logout")
@login_required
def logout():
    logout_user()
    return redirect(url_for("index"))


@app.route("/onboarding", methods=["GET", "POST"])
@login_required
def onboarding():
    form = OnboardingForm()
    if form.validate_on_submit():
        current_user.target_calorie_min = form.calorie_min.data
        current_user.target_calorie_max = form.calorie_max.data
        current_user.savings_goal_percent = form.savings_goal.data

        physical = PhysicalLog(
            user_id=current_user.id,
            weight=form.weight.data,
            glucose=100,
            calories=form.calorie_min.data,
            steps=5000,
            workout_completed=False,
            medication_taken=False,
        )
        revenue = RevenueLog(
            user_id=current_user.id,
            income=form.monthly_income.data,
            expense=form.fixed_expenses.data,
            type="fixed",
        )
        db.session.add_all([physical, revenue])
        db.session.commit()
        flash("Onboarding complete!", "success")
        return redirect(url_for("dashboard"))
    return render_template("onboarding.html", form=form)


@app.route("/dashboard")
@login_required
def dashboard():
    scores, momentum, mode = calculate_momentum_scores(current_user)
    trend = get_weekly_trend(current_user)
    alert = "You're building momentum. Keep entries consistent."
    if mode == "Drag":
        alert = "Drag detected: log all engines today to recover." 
    elif mode == "Acceleration":
        alert = "Acceleration mode active: double down on high-leverage tasks."
    return render_template(
        "dashboard.html",
        scores=scores,
        momentum=momentum,
        mode=mode,
        trend_json=json.dumps(trend),
        alert=alert,
    )


@app.route("/physical", methods=["GET", "POST"])
@login_required
def physical():
    form = PhysicalLogForm()
    if form.validate_on_submit():
        db.session.add(PhysicalLog(
            user_id=current_user.id,
            weight=form.weight.data,
            glucose=form.glucose.data,
            calories=form.calories.data,
            steps=form.steps.data,
            workout_completed=form.workout_completed.data,
            medication_taken=form.medication_taken.data,
            created_at=datetime.utcnow(),
        ))
        db.session.commit()
        flash("Physical log saved.", "success")
        return redirect(url_for("physical"))
    logs = PhysicalLog.query.filter_by(user_id=current_user.id).order_by(PhysicalLog.created_at.desc()).limit(10).all()
    return render_template("physical.html", form=form, logs=logs)


@app.route("/revenue", methods=["GET", "POST"])
@login_required
def revenue():
    form = RevenueLogForm()
    if form.validate_on_submit():
        db.session.add(RevenueLog(
            user_id=current_user.id,
            income=form.income.data,
            expense=form.expense.data,
            type=form.type.data,
            created_at=datetime.utcnow(),
        ))
        db.session.commit()
        flash("Revenue log saved.", "success")
        return redirect(url_for("revenue"))
    logs = RevenueLog.query.filter_by(user_id=current_user.id).order_by(RevenueLog.created_at.desc()).limit(10).all()
    return render_template("revenue.html", form=form, logs=logs)


@app.route("/authority", methods=["GET", "POST"])
@login_required
def authority():
    form = AuthorityLogForm()
    if form.validate_on_submit():
        db.session.add(AuthorityLog(
            user_id=current_user.id,
            learning_hours=form.learning_hours.data,
            content_posted=form.content_posted.data,
            created_at=datetime.utcnow(),
        ))
        db.session.commit()
        flash("Authority log saved.", "success")
        return redirect(url_for("authority"))
    logs = AuthorityLog.query.filter_by(user_id=current_user.id).order_by(AuthorityLog.created_at.desc()).limit(10).all()
    return render_template("authority.html", form=form, logs=logs)


@app.route("/network", methods=["GET", "POST"])
@login_required
def network():
    form = NetworkLogForm()
    if form.validate_on_submit():
        db.session.add(NetworkLog(
            user_id=current_user.id,
            contact_name=form.contact_name.data,
            followup_date=form.followup_date.data,
            collaboration=form.collaboration.data,
            created_at=datetime.utcnow(),
        ))
        db.session.commit()
        flash("Network log saved.", "success")
        return redirect(url_for("network"))
    logs = NetworkLog.query.filter_by(user_id=current_user.id).order_by(NetworkLog.created_at.desc()).limit(10).all()
    return render_template("network.html", form=form, logs=logs)


@app.route("/awareness", methods=["GET", "POST"])
@login_required
def awareness():
    form = AwarenessLogForm()
    if form.validate_on_submit():
        db.session.add(AwarenessLog(
            user_id=current_user.id,
            journal_text=form.journal_text.data,
            reflection_score=form.reflection_score.data,
            created_at=datetime.utcnow(),
        ))
        db.session.commit()
        flash("Awareness log saved.", "success")
        return redirect(url_for("awareness"))
    logs = AwarenessLog.query.filter_by(user_id=current_user.id).order_by(AwarenessLog.created_at.desc()).limit(10).all()
    return render_template("awareness.html", form=form, logs=logs)


@app.context_processor
def inject_today():
    return {"today": date.today()}


with app.app_context():
    db.create_all()


if __name__ == "__main__":
    app.run(debug=True)
