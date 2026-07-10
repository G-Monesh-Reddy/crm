import os
from sqlalchemy import create_engine
from sqlalchemy.orm import declarative_base, sessionmaker
from dotenv import load_dotenv

load_dotenv()

DATABASE_URL = os.getenv("DATABASE_URL", "postgresql://postgres:postgres@localhost:5432/crm_hcp")

def create_database_if_not_exists():
    global DATABASE_URL
    if DATABASE_URL.startswith("postgresql"):
        try:
            # Try connecting directly
            engine_test = create_engine(DATABASE_URL)
            conn = engine_test.connect()
            conn.close()
            engine_test.dispose()
            return
        except Exception as e:
            # Try to connect to 'postgres' and create 'crm_hcp'
            try:
                import psycopg2
                from psycopg2.extensions import ISOLATION_LEVEL_AUTOCOMMIT
                
                # Parse host, user, password, port
                # postgresql://postgres:postgres@localhost:5432/crm_hcp
                url_without_scheme = DATABASE_URL.split("://")[1]
                credentials, host_port_db = url_without_scheme.split("@")
                user, password = credentials.split(":")
                host_port, db_name = host_port_db.split("/")
                if ":" in host_port:
                    host, port = host_port.split(":")
                else:
                    host = host_port
                    port = "5432"
                
                conn = psycopg2.connect(
                    host=host,
                    port=port,
                    user=user,
                    password=password,
                    database="postgres"
                )
                conn.set_isolation_level(ISOLATION_LEVEL_AUTOCOMMIT)
                cursor = conn.cursor()
                cursor.execute(f"SELECT 1 FROM pg_catalog.pg_database WHERE datname = '{db_name}'")
                exists = cursor.fetchone()
                if not exists:
                    cursor.execute(f"CREATE DATABASE {db_name}")
                    print(f"Database '{db_name}' created successfully.")
                cursor.close()
                conn.close()
            except Exception as ex:
                print(f"Could not initialize PostgreSQL database: {ex}. Falling back to SQLite.")
                DATABASE_URL = "sqlite:///./crm_hcp.db"

create_database_if_not_exists()

# SQLite needs special argument for multithreading
connect_args = {"check_same_thread": False} if DATABASE_URL.startswith("sqlite") else {}
engine = create_engine(DATABASE_URL, connect_args=connect_args)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
