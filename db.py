# db.py
import pyodbc

def get_connection():
    conn = pyodbc.connect(
        "DRIVER={ODBC Driver 17 for SQL Server};"
        "SERVER=localhost;"      # igual que en tu SSMS
        "DATABASE=Iglesia;"      # nombre de la BD
        "Trusted_Connection=yes;"  # Windows Authentication
    )
    return conn
