import sqlite3
import pandas as pd

def get_db_connection():
    """
    Creates a connection to a volatile in-memory SQLite database.
    """
    return sqlite3.connect(":memory:", check_same_thread=False)

def load_to_sqlite(df, conn, table_name="sales"):
    """
    Loads a Pandas DataFrame into the SQLite database.
    Ensures datetime columns are formatted as strings for reliable querying.
    """
    # Create a copy to prevent side effects on the original DataFrame
    df_copy = df.copy()

    # Format dates as ISO string for standard SQLite date functions (YYYY-MM-DD)
    if 'Date' in df_copy.columns:
        df_copy['Date'] = df_copy['Date'].dt.strftime('%Y-%m-%d')

    # Write dataframe to SQL
    df_copy.to_sql(table_name, conn, if_exists="replace", index=False)
    conn.commit()

def execute_sql_query(query, conn):
    """
    Executes an SQL query and returns a Pandas DataFrame.
    If the query fails, raises an exception with the error details.
    """
    try:
        # Prevent any destructive queries (security sanity check)
        forbidden = ["drop", "delete", "insert", "update", "alter", "truncate", "create", "grant"]
        query_clean = query.strip().lower()
        if any(f in query_clean for f in forbidden):
            raise ValueError("Only read-only SELECT queries are allowed.")

        result_df = pd.read_sql_query(query, conn)
        return result_df
    except Exception as e:
        raise RuntimeError(f"SQL Execution Error: {str(e)}")

def get_db_schema(conn, table_name="sales"):
    """
    Queries the database table and extracts a detailed schema string.
    Used as context for the AI Agent to formulate accurate SQL queries.
    """
    try:
        cursor = conn.cursor()
        cursor.execute(f"PRAGMA table_info({table_name});")
        columns_info = cursor.fetchall()

        # Format: Column Name (Data Type)
        schema_details = []
        for col in columns_info:
            col_name = col[1]
            col_type = col[2]
            schema_details.append(f"- {col_name} ({col_type})")

        # Also sample a few unique values from categorical columns to improve prompt accuracy
        sample_vals = {}
        categorical_cols = ['Category', 'Region', 'Customer']
        for col in categorical_cols:
            cursor.execute(f"SELECT DISTINCT \"{col}\" FROM {table_name} WHERE \"{col}\" IS NOT NULL LIMIT 5;")
            vals = [str(r[0]) for r in cursor.fetchall()]
            sample_vals[col] = vals

        schema_str = f"Table Name: '{table_name}'\nColumns:\n" + "\n".join(schema_details) + "\n\nCategorical Sample Values for Filter Reference:\n"
        for col, vals in sample_vals.items():
            schema_str += f"- {col}: {', '.join(vals)}\n"

        return schema_str
    except Exception as e:
        return f"Error retrieving schema: {str(e)}"