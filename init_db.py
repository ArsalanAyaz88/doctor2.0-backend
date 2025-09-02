#!/usr/bin/env python3
"""
Database initialization script
Creates all database tables and optionally populates with dummy data
"""

import os
import logging
from sqlalchemy import create_engine
from sqlalchemy.pool import NullPool
from dotenv import load_dotenv
from models.database import Base

# Import all models to ensure they are registered with Base
from models import models

# Set up logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler("init_db.log"),
        logging.StreamHandler() # Also print to console, just in case
    ]
)

def main():
    """Initializes the database by creating all tables."""
    logging.info("--- Database Initialization Script Started ---")
    
    # Load environment variables from .env file
    load_dotenv()
    logging.info("Loaded environment variables from .env file.")
    
    direct_engine = None
    try:
        pooled_url = os.getenv("DATABASE_URL")
        if not pooled_url:
            logging.error("DATABASE_URL environment variable is not set.")
            raise ValueError("DATABASE_URL environment variable is not set.")
            
        direct_url = pooled_url.replace("-pooler.", ".")
        logging.info(f"Using direct URL: {direct_url[:50]}...")
        
        direct_engine = create_engine(direct_url, poolclass=NullPool)
        
        logging.info("Connecting to the database and creating tables...")
        with direct_engine.connect() as connection:
            with connection.begin():
                Base.metadata.create_all(connection)
                
        logging.info("✓ Database tables created successfully!")

    except Exception as e:
        logging.error(f"ERROR: Could not create database tables: {e}", exc_info=True)

    finally:
        if direct_engine:
            direct_engine.dispose()
            logging.info("Database connection closed.")
        logging.info("--- Database Initialization Script Finished ---")

if __name__ == "__main__":
    main()
