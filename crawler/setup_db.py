from sqlalchemy.orm import Session
from sqlalchemy.sql import text
from db import SessionLocal, engine, Base
import crud

# Create tables
Base.metadata.create_all(bind=engine)

def init_db():
    db = SessionLocal()

    # Use WAL mode for better concurrency and performance
    db.execute(text("PRAGMA journal_mode=WAL"))

    # Add URL if none exists
    if not crud.get_all_url_configs(db):
        url_config = {
            "url": "https://www.jensmittelbach.de/"
        }
        new_url_config = crud.add_url_config(db=db, url_config=url_config)

        db.close()
        print("Database initialized successfully with URL:", new_url_config.url)
    else:
        print("Database already initialized!")

if __name__ == "__main__":
    init_db()