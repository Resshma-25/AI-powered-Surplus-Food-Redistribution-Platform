from alembic import context
from db import engine, check
from models import Base


def migrate(**options):
    context.configure(target_metadata=Base.metadata, **options)
    with context.begin_transaction():
        context.run_migrations()


if context.is_offline_mode():
    migrate(url=engine.url, literal_binds=True)
else:
    with engine.connect() as connection:
        check(connection)
        connection.commit()
        migrate(connection=connection)
