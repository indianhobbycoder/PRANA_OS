from datetime import datetime

from flask_login import UserMixin
from flask_sqlalchemy import SQLAlchemy
from werkzeug.security import check_password_hash, generate_password_hash


db = SQLAlchemy()


class User(UserMixin, db.Model):
    __tablename__ = "users"

    id = db.Column(db.Integer, primary_key=True)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)

    target_calorie_min = db.Column(db.Integer, default=1800)
    target_calorie_max = db.Column(db.Integer, default=2000)
    savings_goal_percent = db.Column(db.Float, default=20.0)

    physical_logs = db.relationship("PhysicalLog", backref="user", lazy=True)
    revenue_logs = db.relationship("RevenueLog", backref="user", lazy=True)
    authority_logs = db.relationship("AuthorityLog", backref="user", lazy=True)
    network_logs = db.relationship("NetworkLog", backref="user", lazy=True)
    awareness_logs = db.relationship("AwarenessLog", backref="user", lazy=True)

    def set_password(self, password: str) -> None:
        self.password_hash = generate_password_hash(password)

    def check_password(self, password: str) -> bool:
        return check_password_hash(self.password_hash, password)


class PhysicalLog(db.Model):
    __tablename__ = "physical_logs"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    weight = db.Column(db.Float, nullable=False)
    glucose = db.Column(db.Float, nullable=False)
    calories = db.Column(db.Integer, nullable=False)
    steps = db.Column(db.Integer, nullable=False)
    workout_completed = db.Column(db.Boolean, default=False)
    medication_taken = db.Column(db.Boolean, default=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)


class RevenueLog(db.Model):
    __tablename__ = "revenue_logs"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    income = db.Column(db.Float, default=0.0)
    expense = db.Column(db.Float, default=0.0)
    type = db.Column(db.String(20), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)


class AuthorityLog(db.Model):
    __tablename__ = "authority_logs"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    learning_hours = db.Column(db.Float, nullable=False)
    content_posted = db.Column(db.Boolean, default=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)


class NetworkLog(db.Model):
    __tablename__ = "network_logs"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    contact_name = db.Column(db.String(120), nullable=False)
    followup_date = db.Column(db.Date, nullable=False)
    collaboration = db.Column(db.Boolean, default=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)


class AwarenessLog(db.Model):
    __tablename__ = "awareness_logs"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    journal_text = db.Column(db.Text, nullable=False)
    reflection_score = db.Column(db.Integer, nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
