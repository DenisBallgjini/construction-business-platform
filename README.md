# Partners Construction LTD

A London residential construction portfolio with a quotation workflow and a private enquiry dashboard. Developed from my CS50 final project using Flask, SQLAlchemy, SQLite and server-rendered Jinja templates.

[Watch the 34-second walkthrough](docs/demo.mp4) · [Engineering notes](docs/ENGINEERING.md) · [Deployment guide](docs/DEPLOYMENT.md) · [v1.0 release notes](docs/RELEASE.md)

![Partners Construction homepage with the kitchen photograph and navigation](docs/home.png)

## Follow an enquiry

1. Filter **Our work** by service, open a project and use the arrow keys to browse its photographs.
2. Select **Ask about similar work**. The project name and category carry through to the quotation form.
3. Enter the location, budget, timing and scope, then add a name and email address. Use fictional details in demo mode.
4. Sign in at `/admin`, open the enquiry, add a private note and move it from **New** to **In review**. Filtered results can be exported as CSV.
5. Under **Manage projects**, edit the public catalogue, upload photographs, choose the cover and describe each image. Mark a before-and-after pair only when both images show the same work in sequence.

![Staff dashboard showing a fictional kitchen enquiry](docs/dashboard.png)

The seven example collections group 25 existing photographs by theme. Their titles, descriptions and locations are illustrative. No customer testimonials, performance figures or matching renovation pairs are assumed.

## Run locally

Use Python 3.12 from the repository root. The following commands work on macOS and Linux.

```bash
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m flask upgrade
python -m flask seed
python -m flask set-admin
python -m flask run
```

Open [the website](http://127.0.0.1:5000/) or [the staff dashboard](http://127.0.0.1:5000/admin). The password prompt requires at least 12 characters. There is no shared default password. Run `set-admin` again to rotate it and invalidate prior staff sessions.

Run `upgrade` after pulling schema changes. Run `seed` only on an empty catalogue. Local demo mode stores enquiries under `instance/` and disables mail. A locally generated session key changes on restart unless you export a stable `SECRET_KEY`.

For a visitor-only preview, run `python -m flask --app preview run`. It builds a temporary catalogue, blocks staff routes and discards submissions. No setup commands are needed beyond installing dependencies.

## Verify the build

```bash
python -m pip install -r requirements-dev.txt
python -m playwright install chromium --only-shell
python -m pip check
ruff check .
ruff format --check .
node --check static/js/animations.js
python -m pytest -q
python audit.py
```

Node is used only for the JavaScript syntax check. The [workflow](.github/workflows/test.yml) runs these checks on pushes and pull requests. The [engineering notes](docs/ENGINEERING.md) explain what they cover and what still needs human review. Run `python record.py` to replace the screenshots and video using an isolated database and fictional visitor.

## Project map

| Path | Responsibility |
| --- | --- |
| `business/__init__.py` | Flask factory, session settings, CLI and error handling |
| `business/public.py` | Public pages, validation, quotation handling and mail |
| `business/admin.py` | Staff access, enquiry management, exports and project editing |
| `business/models.py`, `migrations/` | SQLAlchemy models and Alembic upgrades |
| `business/catalogue.py` | Example collections and image processing |
| `templates/`, `static/` | Jinja views, CSS, JavaScript and photographs |
| `tests/` | Isolated Flask and Chromium tests |

## Author

**[Denis Ballgjini](https://github.com/DenisBallgjini)** · Computer Engineering student

I expanded my original CS50 website to explore how a customer-facing portfolio and a staff workflow can share one application.
