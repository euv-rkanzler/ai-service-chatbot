from sqlalchemy.orm import Session
from sqlalchemy import func
from db import Document, UrlConfig

def get_document(db: Session, attr: str, value: str):
    """Get Document."""
    return db.query(Document).filter(func.lower(getattr(Document, attr)) == func.lower(value)).first()

def get_all_documents(db: Session, offset: int = 0, limit: int = 100):
    """Get all Documents with pagination."""
    return db.query(Document).offset(offset).limit(limit).all()

def add_document(db: Session, document: dict):
    """Add a new Document."""
    db_document = Document(**document)
    db.add(db_document)
    db.commit()
    db.refresh(db_document)
    return db_document

def update_document(db: Session, attr: str, value: str, document: dict):
    """Update Document."""
    db_document = db.query(Document).filter(func.lower(getattr(Document, attr)) == func.lower(value)).first()

    for key, value in document.items():
        if hasattr(db_document, key):
            setattr(db_document, key, value)
        else:
            raise AttributeError

    db.commit()
    db.refresh(db_document)
    return db_document

def delete_document(db: Session, attr: str, value: str):
    """Delete Document."""
    db.query(Document).filter(func.lower(getattr(Document, attr)) == func.lower(value)).delete()

    db.commit()
    return

def get_url_config(db: Session, attr: str, value: str):
    """Get UrlConfig."""
    return db.query(UrlConfig).filter(func.lower(getattr(UrlConfig, attr)) == func.lower(value)).first()

def get_all_url_configs(db: Session, offset: int = 0, limit: int = 100):
    """Get all UrlConfigs with pagination."""
    return db.query(UrlConfig).offset(offset).limit(limit).all()

def add_url_config(db: Session, url_config: dict):
    """Add a new UrlConfig."""
    db_url_config = UrlConfig(**url_config)
    db.add(db_url_config)
    db.commit()
    db.refresh(db_url_config)
    return db_url_config

def update_url_config(db: Session, attr: str, value: str, url_config: dict):
    """Update UrlConfig."""
    db_url_config = db.query(UrlConfig).filter(func.lower(getattr(UrlConfig, attr)) == func.lower(value)).first()

    for key, value in url_config.items():
        if hasattr(db_url_config, key):
            setattr(db_url_config, key, value)
        else:
            raise AttributeError

    db.commit()
    db.refresh(db_url_config)
    return db_url_config

def delete_url_config(db: Session, attr: str, value: str):
    """Delete UrlConfig."""
    db.query(UrlConfig).filter(func.lower(getattr(UrlConfig, attr)) == func.lower(value)).delete()

    db.commit()
    return