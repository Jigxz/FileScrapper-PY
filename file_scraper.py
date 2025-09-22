import pandas as pd
from sentence_transformers import SentenceTransformer
import duckdb
import numpy as np
import json

class DuckDBFileScraper:
    def __init__(self, db_file, file_path, text_column, table_name="incidents"):
        self.db_file = db_file
        self.file_path = file_path
        self.text_column = text_column
        self.table_name = table_name
        self.model = SentenceTransformer('all-MiniLM-L6-v2')
        self.con = duckdb.connect(database=self.db_file, read_only=False)

    def setup_database(self):
        """Creates the table, loads data, generates embeddings, and inserts into DuckDB.
        Optimizes by checking for existing data and skipping embedding generation if unchanged."""
        print(f"Setting up database table {self.table_name}...")

        # Read current Excel data
        df = pd.read_excel(self.file_path)
        df = df.dropna(subset=[self.text_column])
        df = df.astype(str)

        # Check if table already exists
        existing_tables = self.con.execute("SHOW TABLES").fetchall()
        table_exists = any(table[0] == self.table_name for table in existing_tables)

        if table_exists:
            print(f"Table {self.table_name} already exists. Checking for changes...")

            # Get existing data count
            existing_count = self.con.execute(f"SELECT COUNT(*) FROM {self.table_name}").fetchone()[0]
            new_count = len(df)

            print(f"Existing records: {existing_count}, New records: {new_count}")

            if existing_count == new_count:
                print("Data count unchanged. Checking if embeddings need regeneration...")

                # Check if we need to regenerate embeddings by comparing a sample of text data
                sample_existing = self.con.execute(f"SELECT \"{self.text_column}\" FROM {self.table_name} LIMIT 5").fetchall()
                sample_new = df[self.text_column].head(5).tolist()

                # Simple comparison - if first 5 records match, assume no changes
                data_changed = len(sample_existing) != len(sample_new)
                if not data_changed:
                    for i in range(min(5, len(sample_existing))):
                        if sample_existing[i][0] != sample_new[i]:
                            data_changed = True
                            break

                if not data_changed:
                    print("Data appears unchanged. Skipping embedding generation and using existing data.")
                    return
                else:
                    print("Data has changed. Regenerating embeddings...")
            else:
                print("Data count changed. Regenerating embeddings...")
        else:
            print(f"Table {self.table_name} does not exist. Creating new table...")

        # Generate embeddings only for new/changed data
        print("Generating embeddings...")
        embeddings = self.model.encode(df[self.text_column].tolist())
        df['vector'] = list(embeddings)

        # Drop and recreate table only if needed
        if table_exists:
            self.con.execute(f"DROP TABLE {self.table_name}")

        print("Inserting data into DuckDB...")
        self.con.register('df_to_insert', df)
        self.con.execute(f"CREATE TABLE {self.table_name} AS SELECT * FROM df_to_insert")
        print("Data insertion complete.")

    def search_sql(self, sql_query, query_vector=None):
        """Executes a SQL query against DuckDB, with optional vector search."""
        
        def cosine_similarity(a, b):
            return np.dot(a, b) / (np.linalg.norm(a) * np.linalg.norm(b))

        self.con.create_function("cosine_similarity", cosine_similarity, ["FLOAT[]", "FLOAT[]"], float)

        print(f"Executing SQL query: {sql_query}")
        if query_vector is not None:
            return self.con.execute(sql_query, [query_vector]).fetchall()
        else:
            return self.con.execute(sql_query).fetchall()

if __name__ == '__main__':
    scraper = DuckDBFileScraper(
        db_file="local_vector_db.duckdb",
        file_path="c:\\Users\\jigne\\VS-AI\\Roblox-Game\\INC.xlsx",
        text_column="Short Desc"
    )

    # Setup the database and table
    scraper.setup_database()

    # Example SQL query with vector search
    query_text = "UI"
    query_vector = scraper.model.encode([query_text])[0]

    sql_query = f"""
    SELECT "INC", "Short Desc", cosine_similarity(vector, ?::FLOAT[]) AS similarity
    FROM {scraper.table_name}
    WHERE "Short Desc" like '%UI%'
    ORDER BY similarity DESC
    LIMIT 3
    """

    search_results = scraper.search_sql(sql_query, query_vector=query_vector)

    print("\n--- SQL Search Results ---")
    # Convert results to a list of dictionaries for nice JSON printing
    results_list = []
    for row in search_results:
        results_list.append({
            'INC Number': row[0],
            'Short Desc': row[1],
            'similarity': row[2]
        })
    print(json.dumps(results_list, indent=2))
