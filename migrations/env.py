from alembic import context

from business.models import db

context.configure(
    connection=context.config.attributes["connection"],
    target_metadata=db.metadata,
    render_as_batch=True,
)
with context.begin_transaction():
    context.run_migrations()
