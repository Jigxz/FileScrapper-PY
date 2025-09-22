
import pandas as pd
import duckdb

def read_from_excel():
    """Read column headers from Excel file"""
    try:
        df = pd.read_excel("c:\\Users\\jigne\\VS-AI\\Roblox-Game\\INC.xlsx", nrows=1)
        print("Column headers from Excel:")
        for col in df.columns:
            print(f"- '{col}'")
    except FileNotFoundError:
        print("Error: INC.xlsx not found.")
    except Exception as e:
        print(f"An error occurred reading Excel: {e}")

def read_from_duckdb():
    """Read data from DuckDB database and display it"""
    try:
        # Connect to the DuckDB database
        con = duckdb.connect("c:\\Users\\jigne\\VS-AI\\Roblox-Game\\local_vector_db.duckdb")

        # Get all table names
        tables = con.execute("SHOW TABLES").fetchall()
        print(f"Found {len(tables)} table(s) in the database:")

        for table in tables:
            table_name = table[0]
            print(f"\n--- Table: {table_name} ---")

            # Get table schema
            schema = con.execute(f"DESCRIBE {table_name}").fetchall()
            print("Schema:")
            for col in schema:
                print(f"  - {col[0]}: {col[1]}")

            # Get first few rows of data
            data = con.execute(f"SELECT * FROM {table_name}").fetchall()
            if data:
                print("Sample data (rows):")
                for i, row in enumerate(data, 1):
                    print(f"  Row {i}")
                    # print(f"  Row {i}: {row}")
            else:
                print("No data found in table.")

        con.close()

    except Exception as e:
        print(f"An error occurred reading from DuckDB: {e}")

# Main execution
if __name__ == "__main__":
    # print("=== Reading from Excel ===")
    # read_from_excel()

    print("\n=== Reading from DuckDB ===")
    read_from_duckdb()
