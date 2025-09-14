import autogen
from autogen import ConversableAgent, UserProxyAgent
import os
import re
import json

class NLToSQLConverter:
    def __init__(self, schema_text, openrouter_api_key):
        self.schema_text = schema_text
        self.api_key = openrouter_api_key

        # Configure LLM
        self.llm_config = {
            "model": "deepseek/deepseek-chat-v3.1:free",
            "api_key": openrouter_api_key,
            "base_url": "https://openrouter.ai/api/v1"
        }

    def process_query(self, nl_query):
        """Process natural language query using multiple AutoGen agents."""
        try:
            # Agent 1: Schema Analyst - Analyzes database schema and understands user intent
            schema_analyst = ConversableAgent(
                name="schema_analyst",
                system_message=f"""You are a database schema analyst. Your role is to:

1. Analyze the database schema and understand table relationships
2. Identify which tables and columns are relevant to the user's query
3. Provide context about the database structure to help generate accurate SQL

Database Schema:
{self.schema_text}

When given a user query, respond with a brief analysis of which tables/columns are needed.""",
                llm_config=self.llm_config,
                human_input_mode="NEVER",
            )

            # Agent 2: SQL Generator - Generates the initial SQL query
            sql_generator = ConversableAgent(
                name="sql_generator",
                system_message=f"""You are an expert SQL query generator for SQLite databases.

Database Schema:
{self.schema_text}

Your task is to generate valid SQLite SQL queries based on user requests and schema analysis.
Always respond with ONLY the SQL query, no explanations or additional text.
Make sure the SQL is syntactically correct and uses the correct table/column names from the schema.

Examples:
User: Show all users
Assistant: SELECT * FROM users;

User: Find products with price greater than 100
Assistant: SELECT * FROM products WHERE price > 100;

User: Get total sales by category
Assistant: SELECT category, SUM(amount) as total_sales FROM sales GROUP BY category;
""",
                llm_config=self.llm_config,
                human_input_mode="NEVER",
            )

            # Agent 3: SQL Validator - Validates and optimizes the generated SQL
            sql_validator = ConversableAgent(
                name="sql_validator",
                system_message=f"""You are a SQL validator and optimizer. Your role is to:

1. Review the generated SQL for correctness
2. Check if it uses appropriate table/column names from the schema
3. Optimize the query for better performance if possible
4. Ensure the SQL follows SQLite syntax rules

Database Schema:
{self.schema_text}

If the SQL is correct, respond with the optimized SQL.
If there are issues, provide the corrected SQL.
Always respond with ONLY the SQL query, no explanations.""",
                llm_config=self.llm_config,
                human_input_mode="NEVER",
            )

            # Agent 4: Results Formatter - Formats query results into readable reports
            results_formatter = ConversableAgent(
                name="results_formatter",
                system_message="""You are a results formatter. Your role is to:

1. Take SQL query results and format them into readable reports
2. Provide summary statistics when appropriate
3. Explain what the results show in plain language
4. Suggest insights or next steps based on the data

Respond with a formatted report that includes:
- Summary of findings
- Key insights
- Formatted data presentation""",
                llm_config=self.llm_config,
                human_input_mode="NEVER",
            )

            # User proxy for managing conversations
            user_proxy = UserProxyAgent(
                name="user_proxy",
                human_input_mode="NEVER",
                code_execution_config=False,
                max_consecutive_auto_reply=10,
            )

            # Step 1: Schema Analysis
            schema_analysis = self._run_agent_conversation(
                user_proxy, schema_analyst,
                f"Analyze this query and identify relevant tables/columns: {nl_query}"
            )

            # Step 2: SQL Generation
            sql_query = self._run_agent_conversation(
                user_proxy, sql_generator,
                f"Based on this schema analysis: {schema_analysis}\n\nGenerate SQL for: {nl_query}"
            )

            # Step 3: SQL Validation
            validated_sql = self._run_agent_conversation(
                user_proxy, sql_validator,
                f"Validate and optimize this SQL: {sql_query}"
            )

            return self._extract_sql(validated_sql)

        except Exception as e:
            raise Exception(f"Error in multi-agent query processing: {e}")

    def _run_agent_conversation(self, user_proxy, agent, message):
        """Run a conversation between user proxy and agent."""
        try:
            user_proxy.initiate_chat(
                agent,
                message=message,
                max_turns=1
            )

            # Get the response
            chat_history = user_proxy.chat_messages[agent]
            if chat_history:
                return chat_history[-1]['content']
            else:
                raise Exception(f"No response from {agent.name}")

        except Exception as e:
            raise Exception(f"Error in agent conversation: {e}")

    def _extract_sql(self, response):
        """Extract SQL query from agent response."""
        # Remove code blocks if present
        response = re.sub(r'```sql\s*', '', response)
        response = re.sub(r'```\s*', '', response)

        # Find SQL-like patterns
        sql_match = re.search(r'(SELECT|INSERT|UPDATE|DELETE|CREATE|DROP|ALTER).*?;', response, re.IGNORECASE | re.DOTALL)
        if sql_match:
            return sql_match.group(0).strip()

        # If no semicolon, take the whole response if it looks like SQL
        if re.match(r'(SELECT|INSERT|UPDATE|DELETE|CREATE|DROP|ALTER)', response.strip(), re.IGNORECASE):
            return response.strip()

        raise Exception(f"Could not extract valid SQL from response: {response}")

    def format_results(self, results_data):
        """Format query results using the results formatter agent."""
        try:
            results_formatter = ConversableAgent(
                name="results_formatter",
                system_message="""You are a results formatter. Your role is to:

1. Take SQL query results and format them into readable reports
2. Provide summary statistics when appropriate
3. Explain what the results show in plain language
4. Suggest insights or next steps based on the data

Respond with a formatted report that includes:
- Summary of findings
- Key insights
- Formatted data presentation""",
                llm_config=self.llm_config,
                human_input_mode="NEVER",
            )

            user_proxy = UserProxyAgent(
                name="user_proxy",
                human_input_mode="NEVER",
                code_execution_config=False,
            )

            # Format the results
            formatted_report = self._run_agent_conversation(
                user_proxy, results_formatter,
                f"Format these query results into a readable report: {json.dumps(results_data, indent=2)}"
            )

            return formatted_report

        except Exception as e:
            # Return basic formatting if agent fails
            return f"Query Results:\n{json.dumps(results_data, indent=2)}"

    def execute_query_via_mcp(self, sql_query: str):
        """Execute SQL query using MCP tool calling."""
        try:
            # Try to call MCP server tool
            import subprocess
            import json
            import os

            # Prepare the tool call as JSON-RPC
            tool_call = {
                "jsonrpc": "2.0",
                "id": 1,
                "method": "tools/call",
                "params": {
                    "name": "execute_sql_query",
                    "arguments": {
                        "query": sql_query
                    }
                }
            }

            # For now, simulate MCP server call by running the server directly
            # In production, this would connect to a running MCP server
            try:
                # Set environment variables for the subprocess
                env = os.environ.copy()
                env["OPENROUTER_API_KEY"] = self.api_key
                db_path = os.getenv("SQLITE_DB_PATH", "../hospital_chain_financials.db")
                env["SQLITE_DB_PATH"] = db_path

                # Run MCP server as subprocess and send tool call
                server_path = os.path.join(os.path.dirname(__file__), "server.py")
                cmd = ["python3", server_path]
                process = subprocess.Popen(
                    cmd,
                    stdin=subprocess.PIPE,
                    stdout=subprocess.PIPE,
                    stderr=subprocess.PIPE,
                    text=True,
                    env=env,
                    cwd=os.path.dirname(server_path)
                )

                # Send the tool call
                process.stdin.write(json.dumps(tool_call) + "\n")
                process.stdin.close()

                # Read response
                output, error = process.communicate(timeout=30)

                if process.returncode == 0 and output:
                    try:
                        # Parse JSON-RPC response
                        response = json.loads(output.strip())
                        if "result" in response:
                            return response["result"]
                    except:
                        pass

            except (subprocess.TimeoutExpired, subprocess.CalledProcessError):
                pass

            # Fallback to direct execution if MCP server call fails
            import sqlite3
            conn = sqlite3.connect(db_path)
            cursor = conn.cursor()

            cursor.execute(sql_query)
            columns = [desc[0] for desc in cursor.description] if cursor.description else []
            rows = cursor.fetchall()

            conn.close()

            return {
                'success': True,
                'columns': columns,
                'rows': [dict(zip(columns, row)) for row in rows],
                'row_count': len(rows)
            }

        except Exception as e:
            return {
                'success': False,
                'error': str(e),
                'query': sql_query
            }