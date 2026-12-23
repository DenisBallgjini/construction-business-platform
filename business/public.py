import os
import smtplib
import ssl
from datetime import date
from email.message import EmailMessage

from email_validator import EmailNotValidError, validate_email
from flask import (
    Blueprint,
    Response,
    abort,
    redirect,
    render_template,
    request,
    send_from_directory,
    url_for,
)
from flask import current_app as app

from . import limiter
from .models import Enquiry, Project, budgets, categories, db

site = Blueprint("site", __name__)


@site.get("/")
def home():
    return render_template(
        "index.html", projects=Project.query.order_by(Project.id).limit(3).all()
    )


@site.get("/about")
def about():
    return render_template("about.html")


@site.get("/portfolio")
def portfolio():
    kind = request.args.get("type", "")
    query = Project.query
    if kind:
        query = query.filter_by(category=kind)
    return render_template("ourwork.html", projects=query.order_by(Project.id).all(), kind=kind)


@site.get("/portfolio/<int:id>")
def detail(id):
    project = db.get_or_404(Project, id)
    related = (
        Project.query.filter(Project.id != id)
        .order_by((Project.category == project.category).desc(), Project.id)
        .limit(2)
        .all()
    )
    return render_template("detail.html", item=project, projects=related)


@site.get("/photos/<name>")
def upload(name):
    return send_from_directory(app.config["UPLOAD_DIR"], name, max_age=86400)


def notify():
    host = os.getenv("SMTP_HOST")
    if not host or app.config["DEMO"]:
        return
    try:
        msg = EmailMessage()
        msg["From"] = os.environ["MAIL_FROM"]
        msg["To"] = os.environ["MAIL_TO"]
        msg["Subject"] = "New project enquiry"
        msg.set_content("Sign in to the Partners dashboard to review the enquiry.")
        with smtplib.SMTP_SSL(
            host,
            int(os.getenv("SMTP_PORT", "465")),
            context=ssl.create_default_context(),
            timeout=5,
        ) as smtp:
            smtp.login(os.environ["SMTP_USER"], os.environ["SMTP_PASSWORD"])
            smtp.send_message(msg)
    except (KeyError, ValueError, OSError, smtplib.SMTPException):
        app.logger.warning("Enquiry saved but email notification failed")


@site.route("/contact", methods=["GET", "POST"])
@limiter.limit("6 per minute", methods=["POST"])
def contact():
    pid = request.args.get("project", type=int)
    item = db.get_or_404(Project, pid) if pid else None
    errors = {}
    if request.method == "POST":
        limits = {
            "name": 100,
            "email": 254,
            "phone": 32,
            "location": 100,
            "category": 40,
            "budget": 40,
            "start": 10,
            "details": 3000,
        }
        data = {k: request.form.get(k, "").strip() for k in limits}
        for k, size in limits.items():
            if len(data[k]) > size or (not data[k] and k not in ("phone", "start")):
                errors[k] = f"Enter up to {size} characters."
        if data["category"] not in categories:
            errors["category"] = "Choose a project type."
        if data["budget"] not in budgets:
            errors["budget"] = "Select a budget or Undecided."
        try:
            data["email"] = validate_email(data["email"], check_deliverability=False).normalized
        except EmailNotValidError:
            errors["email"] = "Provide a valid email address."
        if data["start"]:
            try:
                if date.fromisoformat(data["start"]) < date.today():
                    raise ValueError
            except ValueError:
                errors["start"] = "Choose today or a later date."
        if not errors:
            if app.config.get("PREVIEW"):
                return redirect(url_for("site.thanks"), 303)
            db.session.add(Enquiry(**data, project=item.title if item else ""))
            db.session.commit()
            notify()
            return redirect(url_for("site.thanks"), 303)
    return render_template(
        "contact.html", item=item, errors=errors, today=date.today().isoformat()
    ), 422 if errors else 200


@site.get("/thanks")
def thanks():
    return render_template("thanks.html")


@site.get("/robots.txt")
def robots():
    base = app.config["BASE_URL"]
    rules = "User-agent: *\nDisallow: /admin\nDisallow: /messages\n"
    return Response(
        rules + (f"Sitemap: {base}/sitemap.xml\n" if base else ""),
        mimetype="text/plain",
    )


@site.get("/sitemap.xml")
def sitemap():
    base = app.config["BASE_URL"]
    if not base:
        abort(404)
    paths = ["/", "/about", "/portfolio", "/contact"] + [
        url_for("site.detail", id=x.id) for x in Project.query.all()
    ]
    return Response(
        render_template("sitemap.xml", base=base, paths=paths),
        mimetype="application/xml",
    )
