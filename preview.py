"""Public portfolio preview with a fresh catalogue and no saved submissions."""

import tempfile
from pathlib import Path

from business import create_app

storage = tempfile.TemporaryDirectory()
directory = Path(storage.name)
app = create_app(
    {
        "SQLALCHEMY_DATABASE_URI": "sqlite:///" + str(directory / "preview.sqlite"),
        "UPLOAD_DIR": directory / "photos",
        "DEMO": True,
        "PREVIEW": True,
    }
)
for command in ("upgrade", "seed"):
    result = app.test_cli_runner().invoke(args=[command])
    if result.exception:
        raise result.exception
