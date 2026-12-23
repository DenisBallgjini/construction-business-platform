# Engineering notes

## Request flow

```mermaid
flowchart LR
    V[Visitor] --> P[Public Flask routes]
    S[Staff] --> L[Flask-Login]
    L --> A[Admin Flask routes]
    P --> D[(SQLite via SQLAlchemy)]
    A --> D
    A --> I[Pillow image processing]
    I --> U[Local WebP storage]
    P -->|After commit if configured| M[SMTP alert]
    P --> J[Jinja views]
    A --> J
```

A successful POST redirects to a confirmation page. The enquiry is committed before attempting email delivery. A failed SMTP connection logs a warning and leaves the record available to staff. The visitor-only preview exits before the write or notification.

## Database schema

```mermaid
erDiagram
    ADMIN {
        int id PK
        string password "Werkzeug hash"
        string token "Rotated login identifier"
    }
    PROJECT {
        int id PK
        string title
        string category
        string location
        text description
        json photos "Ordered file and alt pairs"
        boolean comparison
    }
    ENQUIRY {
        int id PK
        datetime created "UTC"
        string name
        string email
        string phone
        string location
        string category
        string budget
        string start "Optional ISO date"
        text details
        string project "Title snapshot"
        string status
        text notes
    }
```

The optional project title is copied when the enquiry is submitted. Editing or removing a listing leaves the original correspondence intact. The catalogue stores image references in display order. Each upload produces two WebP files with generated names. The editor accepts one new photo per save, up to 20 photos per project. The first is the cover. The first two can be labelled as a verified comparison.

The initial migration creates a new database. It never imports historical contact messages. Back up the database together with uploaded files before upgrading. Migrations are forward-only.

## Local verification

- 43 pytest cases covering routing, authentication, session rotation, CSRF, throttling, input validation, filtered CSV exports, image handling, notification behaviour, preview isolation and browser journeys.
- Chromium journeys at 390 and 1366 pixels follow a project through submission, staff review and a new portfolio upload. Tests use temporary databases and do not send mail.
- The axe scan examined the home, portfolio, project, about, quote and confirmation pages at both widths. The local run reported zero automated violations and no horizontal overflow across the 12 initial views.
- A local sample transferred about 140 kB for the first homepage view including resources. The audit reuses a browser page within each viewport, so subsequent loads benefit from caching. Run it again for current figures.

These checks do not measure real-world connection speed, verify contrast on every photograph, or replace keyboard and screen-reader testing. Safari, Firefox, a live mail provider and a hosted production environment remain outside the test matrix.
