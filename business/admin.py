import csv
import io
import secrets
from pathlib import Path

from flask import (
    Blueprint,
    Response,
    abort,
    flash,
    redirect,
    render_template,
    request,
    session,
)
from flask import current_app as app
from flask_login import login_required, login_user, logout_user
from PIL import Image
from werkzeug.security import check_password_hash

from . import limiter
from .catalogue import resize
from .models import Admin, Enquiry, Project, categories, db, statuses

admin = Blueprint("admin", __name__)


@admin.route("/admin/login", methods=["GET", "POST"])
@limiter.limit("5 per minute", methods=["POST"])
def signin():
    if request.method == "POST":
        user = db.session.get(Admin, 1)
        if user and check_password_hash(user.password, request.form.get("password", "")[:1024]):
            session.clear()
            session.permanent = True
            login_user(user)
            return redirect("/admin")
        flash("Sign-in failed. Check your password.")
        return render_template("login.html"), 401
    return render_template("login.html")


@admin.post("/admin/logout")
@login_required
def logout():
    logout_user()
    session.clear()
    return redirect("/")


def filtered():
    q = Enquiry.query
    term = request.args.get("q", "").strip()[:100]
    if term:
        q = q.filter(
            db.or_(
                *(
                    field.icontains(term, autoescape=True)
                    for field in [
                        Enquiry.name,
                        Enquiry.email,
                        Enquiry.details,
                        Enquiry.location,
                        Enquiry.project,
                    ]
                )
            )
        )
    if request.args.get("status"):
        q = q.filter_by(status=request.args["status"])
    return q.order_by(Enquiry.id.desc())


@admin.get("/messages")
@admin.get("/admin")
@login_required
def dashboard():
    counts = dict(
        db.session.query(Enquiry.status, db.func.count(Enquiry.id))
        .group_by(Enquiry.status)
        .all()
    )
    return render_template(
        "messages.html",
        counts=counts,
        rows=filtered().paginate(per_page=20),
        projects=Project.query.order_by(Project.id).all(),
    )


@admin.post("/admin/enquiry/<int:id>")
@login_required
def update(id):
    row = db.get_or_404(Enquiry, id)
    if request.form["status"] not in statuses or len(request.form["notes"]) > 5000:
        abort(400)
    row.status = request.form["status"]
    row.notes = request.form["notes"]
    db.session.commit()
    flash("Enquiry updated.")
    return redirect("/admin")


def cell(value):
    text = str(value)
    return (
        "'" + text
        if text.lstrip().startswith(("=", "+", "-", "@")) or text.startswith(("\r", "\n", "\t"))
        else text
    )


@admin.get("/admin/export")
@login_required
def export():
    stream = io.StringIO()
    writer = csv.writer(stream)
    keys = Enquiry.__table__.columns.keys()
    writer.writerow(keys)
    for row in filtered():
        writer.writerow([cell(getattr(row, k)) for k in keys])
    return Response(
        stream.getvalue(),
        mimetype="text/csv",
        headers={
            "Content-Disposition": "attachment; filename=enquiries.csv",
            "Cache-Control": "no-store",
        },
    )


def discard(photos):
    for p in photos:
        if p["file"].startswith("u-"):
            for prefix in ("", "small-"):
                (Path(app.config["UPLOAD_DIR"]) / (prefix + p["file"])).unlink(missing_ok=True)


@admin.post("/admin/projects/<int:id>/delete")
@login_required
def delete(id):
    item = db.get_or_404(Project, id)
    photos = item.photos
    db.session.delete(item)
    db.session.commit()
    discard(photos)
    return redirect("/admin#projects")


@admin.route("/admin/projects/new", methods=["GET", "POST"])
@admin.route("/admin/projects/<int:id>", methods=["GET", "POST"])
@login_required
def edit(id=None):
    item = db.get_or_404(Project, id) if id else Project(photos=[])
    if request.method == "POST":
        try:
            save(item)
        except ValueError as exc:
            flash(str(exc))
            return render_template("edit.html", item=item), 422
        flash("Portfolio updated.")
        return redirect("/admin#projects")
    return render_template("edit.html", item=item)


def save(item):
    form = request.form
    fields = {
        key: form.get(key, "").strip()
        for key in ("title", "category", "description", "location")
    }
    if fields["category"] not in categories or any(
        not v or len(v) > (2000 if k == "description" else 100) for k, v in fields.items()
    ):
        raise ValueError("Check the title, category, description and location.")
    removed = [p for p in item.photos if p["file"] in form.getlist("remove")]
    photos = [
        dict(p, alt=form.get("alt_" + p["file"], p["alt"]).strip())
        for p in item.photos
        if p not in removed
    ]
    photos.sort(key=lambda p: p["file"] != form.get("cover"))
    image = request.files.get("image")
    alt = form.get("alt", "").strip()
    if image and not 0 < len(alt) <= 160 or any(not 0 < len(p["alt"]) <= 160 for p in photos):
        raise ValueError("Describe each photo in 1–160 characters.")
    compare = "comparison" in form
    count = len(photos) + bool(image)
    if not 1 <= count <= 20 or (compare and count < 2):
        raise ValueError("Keep 1–20 photos. Comparisons require at least two.")
    added = []
    if image:
        filename = "u-" + secrets.token_hex(16) + ".webp"
        added = [{"file": filename, "alt": alt}]
        try:
            with Image.open(image.stream, formats=["JPEG", "PNG", "WEBP"]) as source:
                if source.width * source.height > 24000000:
                    raise ValueError
                resize(source, app.config["UPLOAD_DIR"], filename)
        except (OSError, ValueError, Image.DecompressionBombError):
            discard(added)
            raise ValueError("Choose a valid JPEG, PNG or WebP up to 24 megapixels.") from None
    for key, value in fields.items():
        setattr(item, key, value)
    item.photos = photos + added
    item.comparison = compare
    db.session.add(item)
    try:
        db.session.commit()
    except Exception:
        discard(added)
        raise
    discard(removed)
