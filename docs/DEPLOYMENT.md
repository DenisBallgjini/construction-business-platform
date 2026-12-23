# Running outside development

## Visitor-only preview

The included Render blueprint targets `preview:app` with one Gunicorn worker. After pushing the repository, review the plan and region in your hosting account before creating the service. Automatic deploys are disabled. The preview needs no persistent volume or administrator password. It recreates the example catalogue on startup, suppresses indexing, rejects staff routes and discards submitted details. Use fictional inputs. The server still receives the request.

To smoke test locally with Gunicorn on macOS or Linux:

```bash
gunicorn --bind 127.0.0.1:8080 --workers 1 --threads 4 preview:app
```

## Persistent application

The Procfile targets `app:app`. Use a private, persistent instance directory with one application worker behind HTTPS. Configure the environment through the host or shell. The application does not automatically load .env files.

| Setting | Purpose |
| --- | --- |
| PRODUCTION=1 | Require a configured session signing key |
| SECRET_KEY | Generate a private random value with `python -c 'import secrets; print(secrets.token_hex(32))'` and store in the host secret manager |
| HTTPS=1 | Restrict session cookies to HTTPS |
| INSTANCE_DIR | Absolute writable path for partners.sqlite and photos/ |
| BASE_URL | Public HTTPS origin for robots.txt and sitemap.xml |
| DEMO=1 | Keep illustrative labels, disable indexing and suppress notifications |
| DEMO=0 | Enable real-site behaviour after replacing the sample content |
| SMTP_HOST, SMTP_PORT | Optional implicit TLS SMTP host and port, default 465 |
| SMTP_USER, SMTP_PASSWORD | Credentials for the notification account |
| MAIL_FROM, MAIL_TO | Verified sender and staff recipient |
| PORT | Listening port provided by the host |

1. Install requirements.txt. Mount the persistent directory and export the environment variables for both CLI and server.
2. Run `python -m flask upgrade` and `python -m flask set-admin` in the host terminal. Skip example seeding for a real deployment.
3. Start the Procfile command. Check the public pages and sign in privately. Populate the catalogue and verify the rights to all images including the fixed homepage and about imagery.
4. Verify the business details, agree on a privacy notice and retention process, and test backup restoration. Review the previous repository history separately before accepting genuine enquiries.
5. With demo mode off, submit a controlled test, confirm dashboard delivery and verify optional SMTP notifications. Alerts contain no customer details and are sent synchronously without retries.

## Limits

This design is for a small, single-administrator installation. SQLite and local uploads need persistent storage. Do not serve the instance directory as a static folder. Back up both the SQLite file and photos while writes are stopped. CSV files contain customer details and staff notes.

The default request limiter is in memory and resets on restart. A reverse proxy may make many visitors share the same source address. Configure trusted proxy handling at the hosting boundary and test rate limits there before public intake. For multiple workers use shared limiter storage, a server database and shared media storage. There is no background job queue, password recovery by email or audit trail.
