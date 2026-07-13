import os
from dotenv import load_dotenv
from sqlalchemy import create_engine, text

load_dotenv()

DB_USER = os.getenv("DB_USER")
DB_PASSWORD = os.getenv("DB_PASSWORD")
DB_HOST = os.getenv("DB_HOST", "localhost")
DB_PORT = os.getenv("DB_PORT", "5432")
DB_NAME = os.getenv("DB_NAME", "testing_fastapi_db")

def get_engine(db_name=None):
    name = db_name or DB_NAME
    url = f"postgresql+psycopg2://{DB_USER}:{DB_PASSWORD}@{DB_HOST}:{DB_PORT}/{name}"
    return create_engine(url, pool_pre_ping=True, future=True)

engine = get_engine()

def create_database_if_not_exists():
    """Create the database itself if it doesn't exist"""
    admin_url = f"postgresql+psycopg2://{DB_USER}:{DB_PASSWORD}@{DB_HOST}:{DB_PORT}/postgres"
    admin_engine = create_engine(admin_url, isolation_level="AUTOCOMMIT")

    try:
        with admin_engine.connect() as conn:
            result = conn.execute(text(f"SELECT 1 FROM pg_database WHERE datname = '{DB_NAME}'"))
            if not result.scalar():
                print(f"🛠️  Creating database '{DB_NAME}'...")
                conn.execute(text(f"CREATE DATABASE {DB_NAME}"))
                print(f"✅ Database '{DB_NAME}' created successfully!")
            else:
                print(f"✅ Database '{DB_NAME}' already exists.")
    except Exception as e:
        print(f"⚠️ Could not create database: {e}")
    finally:
        admin_engine.dispose()



# import os
# from dotenv import load_dotenv
# from sqlalchemy import create_engine
# from faker import Faker

# load_dotenv()

# DB_USER = os.getenv("DB_USER")
# DB_PASSWORD = os.getenv("DB_PASSWORD")
# DB_HOST = os.getenv("DB_HOST")
# DB_PORT = os.getenv("DB_PORT")
# DB_NAME = os.getenv("DB_NAME")

# DB_URL = f"postgresql+psycopg2://{DB_USER}:{DB_PASSWORD}@{DB_HOST}:{DB_PORT}/{DB_NAME}"

# engine = create_engine(DB_URL, pool_pre_ping=True, future=True)

# fake = Faker()
# Faker.seed(42)  # reproducible fake data across runs — see note in README/chat