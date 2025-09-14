import sqlite3
import json

class SQLExecutor:
    def __init__(self, db_path):
        self.db_path = db_path

    def execute_query(self, sql_query):
        """Execute a SQL query and return results as JSON."""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()

            # Execute the query
            cursor.execute(sql_query)

            # Get column names
            columns = [desc[0] for desc in cursor.description] if cursor.description else []

            # Fetch all results
            rows = cursor.fetchall()

            # Convert to list of dicts
            results = []
            for row in rows:
                result_dict = {}
                for i, col in enumerate(columns):
                    result_dict[col] = row[i]
                results.append(result_dict)

            conn.close()

            return {
                'success': True,
                'columns': columns,
                'rows': results,
                'row_count': len(results)
            }

        except sqlite3.Error as e:
            return {
                'success': False,
                'error': str(e),
                'sql': sql_query
            }

    def execute_update(self, sql_query):
        """Execute an UPDATE/INSERT/DELETE query."""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()

            cursor.execute(sql_query)
            conn.commit()

            affected_rows = cursor.rowcount

            conn.close()

            return {
                'success': True,
                'affected_rows': affected_rows,
                'sql': sql_query
            }

        except sqlite3.Error as e:
            return {
                'success': False,
                'error': str(e),
                'sql': sql_query
            }