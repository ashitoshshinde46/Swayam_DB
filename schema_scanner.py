import sqlite3
import os

class SchemaScanner:
    def __init__(self, db_path):
        self.db_path = db_path
        if not os.path.exists(db_path):
            raise FileNotFoundError(f"Database file not found: {db_path}")

    def get_schema(self):
        """Scan and return the database schema as a dictionary."""
        schema = {}
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()

            # Get all table names
            cursor.execute("SELECT name FROM sqlite_master WHERE type='table';")
            tables = cursor.fetchall()

            for table in tables:
                table_name = table[0]
                if table_name.startswith('sqlite_'):
                    continue  # Skip internal tables

                # Get column info for each table
                cursor.execute(f"PRAGMA table_info({table_name});")
                columns = cursor.fetchall()

                schema[table_name] = []
                for col in columns:
                    col_info = {
                        'name': col[1],
                        'type': col[2],
                        'not_null': bool(col[3]),
                        'default_value': col[4],
                        'primary_key': bool(col[5])
                    }
                    schema[table_name].append(col_info)

            conn.close()
            return schema
        except sqlite3.Error as e:
            raise Exception(f"Error scanning schema: {e}")

    def get_schema_text(self):
        """Return schema as formatted text for LLM context."""
        schema = self.get_schema()
        text = "Database Schema:\n\n"
        for table, columns in schema.items():
            text += f"Table: {table}\n"
            for col in columns:
                nullable = "NOT NULL" if col['not_null'] else "NULL"
                pk = "PRIMARY KEY" if col['primary_key'] else ""
                default = f"DEFAULT {col['default_value']}" if col['default_value'] else ""
                text += f"  - {col['name']} {col['type']} {nullable} {pk} {default}\n"
            text += "\n"
        return text