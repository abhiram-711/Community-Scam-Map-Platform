"""
Database configuration and session management.
Supports SQLite out of the box and PostgreSQL in production via DATABASE_URL.
"""
import os
from sqlalchemy import create_engine
from sqlalchemy.orm import declarative_base, sessionmaker

DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./backend/data/scam_community.db")

# SQLite needs connect_args={"check_same_thread": False}
if DATABASE_URL.startswith("sqlite"):
    engine = create_engine(DATABASE_URL, connect_args={"check_same_thread": False})
else:
    # PostgreSQL configuration
    # Render / Heroku postgres URLs often use postgres:// which SQLAlchemy deprecated in favor of postgresql://
    if DATABASE_URL.startswith("postgres://"):
        DATABASE_URL = DATABASE_URL.replace("postgres://", "postgresql://", 1)
    engine = create_engine(DATABASE_URL, pool_pre_ping=True)

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

def init_db():
    import backend.app.models
    Base.metadata.create_all(bind=engine)

    # Safe lightweight schema auto-migration for existing SQLite / Postgres tables
    try:
        from sqlalchemy import inspect, text
        inspector = inspect(engine)
        
        # Check 'reports' table columns
        if "reports" in inspector.get_table_names():
            report_cols = {col["name"] for col in inspector.get_columns("reports")}
            new_report_cols = [
                ("credibility_score", "FLOAT DEFAULT 50.0"),
                ("abuse_risk_score", "FLOAT DEFAULT 0.0"),
                ("confidence_level", "VARCHAR(32) DEFAULT 'LOW'"),
                ("assessment", "VARCHAR(64) DEFAULT 'LOW_CONFIDENCE'"),
                ("reason_codes", "TEXT"),
                ("evidence_quality_score", "FLOAT DEFAULT 0.0"),
                ("nlp_detected_category", "VARCHAR(64)")
            ]
            with engine.connect() as conn:
                for col_name, col_def in new_report_cols:
                    if col_name not in report_cols:
                        conn.execute(text(f"ALTER TABLE reports ADD COLUMN {col_name} {col_def}"))
                conn.commit()

        # Check 'identifier_summaries' table columns
        if "identifier_summaries" in inspector.get_table_names():
            sum_cols = {col["name"] for col in inspector.get_columns("identifier_summaries")}
            new_sum_cols = [
                ("independence_score", "FLOAT DEFAULT 1.0"),
                ("coordinated_abuse_detected", "BOOLEAN DEFAULT 0"),
                ("internal_assessment", "VARCHAR(64) DEFAULT 'LOW_CONFIDENCE'")
            ]
            with engine.connect() as conn:
                for col_name, col_def in new_sum_cols:
                    if col_name not in sum_cols:
                        conn.execute(text(f"ALTER TABLE identifier_summaries ADD COLUMN {col_name} {col_def}"))
                conn.commit()
    except Exception as e:
        # Tables might be brand new or created in-memory, ignore if already up-to-date
        pass
