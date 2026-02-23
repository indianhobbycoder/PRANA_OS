from flask_wtf import FlaskForm
from wtforms import BooleanField, DateField, EmailField, FloatField, IntegerField, PasswordField, SelectField, StringField, SubmitField, TextAreaField
from wtforms.validators import DataRequired, Email, EqualTo, Length, NumberRange


class RegisterForm(FlaskForm):
    email = EmailField("Email", validators=[DataRequired(), Email()])
    password = PasswordField("Password", validators=[DataRequired(), Length(min=8)])
    confirm_password = PasswordField(
        "Confirm Password",
        validators=[DataRequired(), EqualTo("password", message="Passwords must match")],
    )
    submit = SubmitField("Create Account")


class LoginForm(FlaskForm):
    email = EmailField("Email", validators=[DataRequired(), Email()])
    password = PasswordField("Password", validators=[DataRequired()])
    submit = SubmitField("Login")


class OnboardingForm(FlaskForm):
    weight = FloatField("Current Weight (kg)", validators=[DataRequired(), NumberRange(min=30, max=250)])
    monthly_income = FloatField("Monthly Income (₹)", validators=[DataRequired(), NumberRange(min=0)])
    fixed_expenses = FloatField("Fixed Expenses (₹)", validators=[DataRequired(), NumberRange(min=0)])
    calorie_min = IntegerField("Calorie Min", validators=[DataRequired(), NumberRange(min=1000, max=4000)])
    calorie_max = IntegerField("Calorie Max", validators=[DataRequired(), NumberRange(min=1000, max=4000)])
    savings_goal = FloatField("Savings Goal (%)", validators=[DataRequired(), NumberRange(min=0, max=90)])
    submit = SubmitField("Complete Setup")


class PhysicalLogForm(FlaskForm):
    weight = FloatField("Weight (kg)", validators=[DataRequired()])
    glucose = FloatField("Glucose (mg/dL)", validators=[DataRequired()])
    calories = IntegerField("Calories", validators=[DataRequired()])
    steps = IntegerField("Steps", validators=[DataRequired()])
    workout_completed = BooleanField("Workout Completed")
    medication_taken = BooleanField("Medication Taken")
    submit = SubmitField("Save Physical Log")


class RevenueLogForm(FlaskForm):
    income = FloatField("Income (₹)", validators=[DataRequired(), NumberRange(min=0)])
    expense = FloatField("Expense (₹)", validators=[DataRequired(), NumberRange(min=0)])
    type = SelectField("Expense Type", choices=[("fixed", "Fixed"), ("variable", "Variable")], validators=[DataRequired()])
    submit = SubmitField("Save Revenue Log")


class AuthorityLogForm(FlaskForm):
    learning_hours = FloatField("Learning Hours", validators=[DataRequired(), NumberRange(min=0, max=24)])
    content_posted = BooleanField("Posted content today")
    submit = SubmitField("Save Authority Log")


class NetworkLogForm(FlaskForm):
    contact_name = StringField("Contact Name", validators=[DataRequired(), Length(max=120)])
    followup_date = DateField("Follow-up Date", validators=[DataRequired()])
    collaboration = BooleanField("Collaboration opportunity")
    submit = SubmitField("Save Network Log")


class AwarenessLogForm(FlaskForm):
    journal_text = TextAreaField("Journal", validators=[DataRequired(), Length(max=1000)])
    reflection_score = IntegerField("Reflection Score (0-100)", validators=[DataRequired(), NumberRange(min=0, max=100)])
    submit = SubmitField("Save Awareness Log")
