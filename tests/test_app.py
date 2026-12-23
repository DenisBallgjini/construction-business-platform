import io

import pytest
from PIL import Image

from business.models import Enquiry, Project

quote = {
    "name": "Sample Visitor",
    "email": "visitor@example.org",
    "location": "London",
    "category": "Kitchens",
    "budget": "Undecided",
    "details": "Test kitchen",
}
project = {
    "title": "Sample",
    "location": "London",
    "category": "Interiors",
    "description": "Test scope",
    "alt": "Blue wall",
}


@pytest.mark.parametrize(
    "path",
    [
        "/",
        "/portfolio",
        "/about",
        "/contact",
        "/portfolio/1",
        "/thanks",
        "/robots.txt",
        "/sitemap.xml",
        "/admin/login",
        "/static/photos/7.webp",
    ],
)
def test_public(client, path):
    assert client.get(path).status_code == 200


@pytest.mark.parametrize(
    "path",
    [
        "/messages",
        "/admin",
        "/admin/export",
        "/admin/projects/new",
        "/admin/projects/1",
    ],
)
def test_private(client, path):
    r = client.get(path)
    assert r.status_code == 302 and "/admin/login" in r.location


@pytest.mark.parametrize(
    "path", ["/admin/projects/1/delete", "/admin/enquiry/1", "/admin/projects/new"]
)
def test_write_protected(client, path):
    assert client.post(path).status_code == 302


def test_login(client):
    assert client.post("/admin/login", data={"password": "wrong"}).status_code == 401
    assert client.get("/messages").status_code == 302


def test_logout(staff):
    assert staff.get("/messages").status_code == 200
    staff.post("/admin/logout")
    assert staff.get("/admin").status_code == 302


def test_rotation(app, staff):
    result = app.test_cli_runner().invoke(
        args=["set-admin"], input="a-new-test-secret\na-new-test-secret\n"
    )
    assert result.exit_code == 0
    assert staff.get("/admin").status_code == 302


def test_csrf(app, client):
    app.config["WTF_CSRF_ENABLED"] = True
    assert client.post("/contact", data=quote).status_code == 400
    assert client.post("/admin/login").status_code == 400


@pytest.mark.parametrize(
    "change",
    [
        {"email": "invalid"},
        {"name": " "},
        {"details": "x" * 3001},
        {"start": "2000-01-01"},
        {"start": "later"},
        {"budget": "bad"},
        {"category": "bad"},
        {"phone": "0" * 33},
    ],
)
def test_bad_quote(app, client, change):
    assert client.post("/contact", data=quote | change).status_code == 422
    with app.app_context():
        assert not Enquiry.query.count()


def test_lifecycle(staff):
    assert (
        staff.post(
            "/contact?project=1",
            data=quote | {"name": "=Sample", "details": "<b>test</b>"},
        ).status_code
        == 303
    )
    page = staff.get("/admin?q=sample")
    assert b"The sage kitchen" in page.data and b"&lt;b&gt;" in page.data
    assert b"=Sample" not in staff.get("/admin?q=absent").data
    assert (
        staff.post("/admin/enquiry/1", data={"status": "invalid", "notes": ""}).status_code
        == 400
    )
    staff.post("/admin/enquiry/1", data={"status": "Quoted", "notes": "Private note"})
    csv = staff.get("/admin/export?status=Quoted")
    assert b"'=Sample" in csv.data and b"Private note" in csv.data
    assert b"Sample" not in staff.get("/admin/export?status=New").data
    assert csv.headers["Cache-Control"] == "no-store"


def picture():
    buf = io.BytesIO()
    Image.new("RGB", (90, 60), "blue").save(buf, "PNG")
    buf.seek(0)
    return (buf, "test.png")


def test_editor(staff, app):
    assert (
        staff.post("/admin/projects/new", data=project | {"image": picture()}).status_code
        == 302
    )
    with app.app_context():
        item = Project.query.filter_by(title="Sample").one()
        url = "/admin/projects/" + str(item.id)
        image = "/photos/" + item.photos[0]["file"]
    assert staff.get(image).mimetype == "image/webp"
    assert (
        staff.post(url, data=project | {"image": picture(), "comparison": "on"}).status_code
        == 302
    )
    assert b"Before" in staff.get("/portfolio/8").data
    staff.post(url + "/delete")
    assert staff.get(image).status_code == 404
    assert staff.get("/portfolio/8").status_code == 404


def test_bad_upload(staff):
    assert (
        staff.post(
            "/admin/projects/new",
            data=project | {"image": (io.BytesIO(b"invalid"), "bad.png")},
        ).status_code
        == 422
    )


def test_filter(client):
    page = client.get("/portfolio?type=Kitchens")
    assert b"The sage kitchen" in page.data and b"Garden elevations" not in page.data


def test_headers(client):
    page = client.get("/")
    assert "frame-ancestors" in page.headers["Content-Security-Policy"]
    assert page.headers["Cache-Control"] == "no-store"


def test_mail_failure(app, client, monkeypatch):
    app.config["DEMO"] = False
    monkeypatch.setenv("SMTP_HOST", "example.org")
    monkeypatch.delenv("MAIL_FROM", raising=False)
    assert client.post("/contact", data=quote).status_code == 303
    with app.app_context():
        assert Enquiry.query.count() == 1


def test_public_preview(app, client):
    app.config["PREVIEW"] = True
    assert client.get("/admin").status_code == 404
    assert client.get("/messages").status_code == 404
    assert b"discarded" in client.post("/contact", data=quote, follow_redirects=True).data
    with app.app_context():
        assert Enquiry.query.count() == 0


def test_mail_contains_no_customer_data(app, client, monkeypatch):
    from unittest.mock import patch

    app.config["DEMO"] = False
    for name in ["SMTP_HOST", "MAIL_FROM", "MAIL_TO", "SMTP_USER", "SMTP_PASSWORD"]:
        monkeypatch.setenv(name, "demo@example.org")
    monkeypatch.setenv("SMTP_PORT", "465")
    with patch("business.public.smtplib.SMTP_SSL") as smtp:
        client.post("/contact", data=quote)
        message = smtp.return_value.__enter__.return_value.send_message.call_args.args[0]
        assert quote["email"] not in str(message)
        assert quote["details"] not in str(message)


def test_demo_mail_disabled(client, monkeypatch):
    from unittest.mock import patch

    monkeypatch.setenv("SMTP_HOST", "example.org")
    with patch("business.public.smtplib.SMTP_SSL") as smtp:
        client.post("/contact", data=quote)
        smtp.assert_not_called()


def test_throttle(tmp_path):
    from business import create_app

    app = create_app(
        {
            "TESTING": True,
            "UPLOAD_DIR": tmp_path,
            "SQLALCHEMY_DATABASE_URI": "sqlite://",
            "RATELIMIT_ENABLED": True,
            "WTF_CSRF_ENABLED": False,
        }
    )
    client = app.test_client()
    for _ in range(6):
        assert client.post("/contact").status_code == 422
    assert client.post("/contact").status_code == 429


def test_photo_files(app):
    from pathlib import Path

    with app.app_context():
        photos = [p for item in Project.query.all() for p in item.photos]
        assert len({p["file"] for p in photos}) == 25
        for p in photos:
            assert p["alt"]
            for prefix in ("", "small-"):
                with Image.open(
                    Path(app.static_folder) / "photos" / (prefix + p["file"])
                ) as photo:
                    assert photo.format == "WEBP"
                    assert not photo.getexif()
