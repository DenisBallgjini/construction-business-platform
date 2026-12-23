from datetime import UTC, datetime

from flask_login import UserMixin
from flask_sqlalchemy import SQLAlchemy

db = SQLAlchemy()
categories = ("Kitchens", "Interiors", "Exteriors", "Bathrooms", "Restoration")
statuses = ("New", "In review", "Quoted", "Won", "Closed")
budgets = ("Undecided", "Under £25k", "£25k – £75k", "£75k – £150k", "£150k+")


class Admin(UserMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    password = db.Column(db.String, nullable=False)
    token = db.Column(db.String, nullable=False)

    def get_id(self):
        return self.token


class Project(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String, nullable=False)
    category = db.Column(db.String, nullable=False)
    location = db.Column(db.String, nullable=False)
    description = db.Column(db.Text, nullable=False)
    photos = db.Column(db.JSON, nullable=False)
    comparison = db.Column(db.Boolean, default=False, nullable=False)


class Enquiry(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    created = db.Column(db.DateTime, default=lambda: datetime.now(UTC), nullable=False)
    name = db.Column(db.String, nullable=False)
    email = db.Column(db.String, nullable=False)
    phone = db.Column(db.String, nullable=False)
    location = db.Column(db.String, nullable=False)
    category = db.Column(db.String, nullable=False)
    budget = db.Column(db.String, nullable=False)
    start = db.Column(db.String, nullable=False)
    details = db.Column(db.Text, nullable=False)
    project = db.Column(db.String, default="", nullable=False)
    status = db.Column(db.String, default="New", nullable=False)
    notes = db.Column(db.Text, default="", nullable=False)
