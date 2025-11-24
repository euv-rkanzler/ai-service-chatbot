from sqlalchemy import create_engine, Column, Integer, String, Boolean, DateTime, Table, ForeignKey
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker, relationship, Mapped, validates
from sqlalchemy.sql import func
from config import settings

# Database URL
DATABASE_URL = settings.database_url

engine = create_engine(DATABASE_URL, connect_args={"check_same_thread": False})
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

Base = declarative_base()

class Document(Base):
    __tablename__ = "document"

    id = Column(Integer, primary_key=True, index=True)
    url_config_id = Column(Integer, ForeignKey("url_config.id"))
    vector_file_id = Column(String, nullable=True, default=None)
    old_file_id = Column(String, nullable=True, default=None)
    url = Column(String, nullable=False, unique=True, index=True)
    title = Column(String, nullable=True, default=None)
    safe_title = Column(String, nullable=True, default=None)
    language = Column(String, nullable=True, default=None)
    summary = Column(String, nullable=True, default=None)
    tags = Column(String, nullable=True, default=None)
    markdown_content = Column(String, nullable=True, default=None)
    markdown_hash = Column(String, nullable=True, default=None, index=True)
    page_type = Column(String, nullable=True, default=None)
    no_upload = Column(Boolean, nullable=False, default=False)
    is_stale = Column(Boolean, nullable=False, default=False)
    created_on = Column(DateTime, default=func.now())
    modified_on = Column(DateTime, default=func.now(), onupdate=func.now())

    # Establish the relationship to the UrlConfig model
    url_config = relationship("UrlConfig", back_populates="document")

class UrlConfig(Base):
    __tablename__ = "url_config"

    id = Column(Integer, primary_key=True, index=True)
    url = Column(String, nullable=False, index=True)
    recordset = Column(String, nullable=True, default=None)
    depth = Column(Integer, nullable=False, default=10)
    wildcard_pattern = Column(String, nullable=True, default=None)
    sort_order = Column(Integer, nullable=False, default=0)
    created_on = Column(DateTime, default=func.now())
    modified_on = Column(DateTime, default=func.now(), onupdate=func.now())

    # Establish the relationship to the Document model
    document = relationship("Document", back_populates="url_config")

# Create tables
Base.metadata.create_all(bind=engine)

def get_db():
    """Dependency to get database session."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()