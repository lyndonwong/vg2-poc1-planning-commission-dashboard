"""Database connection and initialization utilities."""

import sqlite3
import pandas as pd
import streamlit as st
from pathlib import Path

def get_database_path():
    """Get path to SQLite database file."""
    # Use a persistent location in Codespaces
    db_dir = Path(__file__).parent.parent / "data"
    db_dir.mkdir(exist_ok=True)
    return db_dir / "planning_commission.db"

@st.cache_resource
def init_database():
    """Initialize SQLite database from CSV files."""
    db_path = get_database_path()
    conn = sqlite3.connect(str(db_path), check_same_thread=False)

    # Define data directory
    data_dir = Path(__file__).parent.parent / "data"

    # Load CSV files
    csv_files = {
        'projects': 'projects_fixed.csv',
        'votes': 'votes_fixed.csv',
        'commissioners': 'commissioners_fixed_v2.csv',
        'public': 'public_fixed.csv',
        'meetings': 'meetings_fixed.csv'
    }

    for table_name, csv_file in csv_files.items():
        csv_path = data_dir / csv_file
        if csv_path.exists():
            df = pd.read_csv(csv_path)
            df.to_sql(table_name, conn, if_exists='replace', index=False)
            print(f"Loaded{len(df)} rows into{table_name}")
        else:
            st.warning(f"CSV file not found:{csv_path}")

    # Create indexes for performance
    conn.execute('CREATE INDEX IF NOT EXISTS idx_votes_commissioner ON votes(commissioner_name)')
    conn.execute('CREATE INDEX IF NOT EXISTS idx_votes_project ON votes(project_id)')
    conn.execute('CREATE INDEX IF NOT EXISTS idx_projects_type ON projects(project_type)')
    conn.execute('CREATE INDEX IF NOT EXISTS idx_public_position ON public(position)')
    conn.execute('CREATE INDEX IF NOT EXISTS idx_meetings_project ON meetings(project_id)')

    conn.commit()
    return conn

def get_connection():
    """Get database connection (creates if doesn't exist)."""
    return init_database()