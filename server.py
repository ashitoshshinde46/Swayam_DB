#!/usr/bin/env python3

import asyncio
import os
import sys
import json
from mcp.server import Server
from mcp.server.stdio import stdio_server
from mcp.types import (
    Tool,
    TextContent,
    PromptMessage
)

from schema_scanner import SchemaScanner
from sql_executor import SQLExecutor
from nl_to_sql import NLToSQLConverter

# Environment variables
DB_PATH = os.getenv("SQLITE_DB_PATH", "data/hospital_chain_financials.db")
OPENROUTER_API_KEY = os.getenv("OPENROUTER_API_KEY")

if not OPENROUTER_API_KEY:
    print("Error: OPENROUTER_API_KEY environment variable is required", file=sys.stderr)
    sys.exit(1)

# Initialize components
try:
    schema_scanner = SchemaScanner(DB_PATH)
    schema_text = schema_scanner.get_schema_text()
    sql_executor = SQLExecutor(DB_PATH)
    nl_converter = NLToSQLConverter(schema_text, OPENROUTER_API_KEY)
except Exception as e:
    print(f"Error initializing components: {e}", file=sys.stderr)
    sys.exit(1)

# Create MCP server
server = Server("sqlite-nl-query-server")

TOOLS = [
    Tool(
        name="execute_nl_query",
        description="Execute a natural language query on the SQLite database. Converts the query to SQL using AI, then executes it and returns results.",
        inputSchema={
            "type": "object",
            "properties": {
                "query": {
                    "type": "string",
                    "description": "Natural language description of the query to execute"
                }
            },
            "required": ["query"]
        }
    ),
    Tool(
        name="execute_sql_query",
        description="Execute a raw SQL query on the SQLite database and return results.",
        inputSchema={
            "type": "object",
            "properties": {
                "query": {
                    "type": "string",
                    "description": "Raw SQL query to execute"
                }
            },
            "required": ["query"]
        }
    ),
    Tool(
        name="get_database_schema",
        description="Get the current database schema information.",
        inputSchema={
            "type": "object",
            "properties": {},
            "required": []
        }
    )
]

@server.list_tools()
async def handle_list_tools() -> list[Tool]:
    """List available tools."""
    return TOOLS

@server.call_tool()
async def handle_call_tool(name: str, arguments: dict) -> list[TextContent]:
    """Handle tool calls."""
    if name == "execute_nl_query":
        query = arguments.get("query", "")
        try:
            # Multi-agent processing: schema analysis, SQL generation, validation
            sql_query = nl_converter.process_query(query)

            # Execute the SQL
            if sql_query.upper().strip().startswith(('SELECT', 'PRAGMA')):
                result = sql_executor.execute_query(sql_query)
            else:
                result = sql_executor.execute_update(sql_query)

            # Format result as JSON string
            result_text = json.dumps(result, indent=2)

        except Exception as e:
            error_result = {
                'success': False,
                'error': str(e),
                'original_query': query
            }
            result_text = json.dumps(error_result, indent=2)

        return [TextContent(type="text", text=result_text)]

    elif name == "execute_sql_query":
        sql_query = arguments.get("query", "")
        try:
            # Execute the raw SQL query
            if sql_query.upper().strip().startswith(('SELECT', 'PRAGMA')):
                result = sql_executor.execute_query(sql_query)
            else:
                result = sql_executor.execute_update(sql_query)

            # Format result as JSON string
            result_text = json.dumps(result, indent=2)

        except Exception as e:
            error_result = {
                'success': False,
                'error': str(e),
                'query': sql_query
            }
            result_text = json.dumps(error_result, indent=2)

        return [TextContent(type="text", text=result_text)]

    elif name == "get_database_schema":
        return [TextContent(type="text", text=schema_text)]

    else:
        raise ValueError(f"Unknown tool: {name}")

async def main():
    """Main server loop."""
    async with stdio_server() as (read_stream, write_stream):
        await server.run(
            read_stream,
            write_stream,
            server.create_initialization_options()
        )

# Also support direct JSON-RPC calls for tool execution
def handle_json_rpc_call(json_rpc_request):
    """Handle direct JSON-RPC tool calls."""
    try:
        import asyncio
        import json

        # Parse the request
        if isinstance(json_rpc_request, str):
            request = json.loads(json_rpc_request)
        else:
            request = json_rpc_request

        method = request.get("method")
        params = request.get("params", {})
        request_id = request.get("id")

        if method == "tools/call":
            tool_name = params.get("name")
            arguments = params.get("arguments", {})

            # Simulate async tool call
            if tool_name == "execute_sql_query":
                sql_query = arguments.get("query", "")
                try:
                    # Execute the raw SQL query
                    if sql_query.upper().strip().startswith(('SELECT', 'PRAGMA')):
                        result = sql_executor.execute_query(sql_query)
                    else:
                        result = sql_executor.execute_update(sql_query)

                    # Format result as JSON string
                    result_text = json.dumps(result)

                except Exception as e:
                    error_result = {
                        'success': False,
                        'error': str(e),
                        'query': sql_query
                    }
                    result_text = json.dumps(error_result)

                # Return JSON-RPC response
                response = {
                    "jsonrpc": "2.0",
                    "id": request_id,
                    "result": json.loads(result_text)
                }
                return json.dumps(response)

        # Default error response
        error_response = {
            "jsonrpc": "2.0",
            "id": request_id,
            "error": {
                "code": -32601,
                "message": f"Method {method} not found"
            }
        }
        return json.dumps(error_response)

    except Exception as e:
        error_response = {
            "jsonrpc": "2.0",
            "id": request.get("id") if isinstance(json_rpc_request, dict) else None,
            "error": {
                "code": -32700,
                "message": f"Parse error: {str(e)}"
            }
        }
        return json.dumps(error_response)

# Support both async server and direct JSON-RPC calls
if __name__ == "__main__":
    import sys
    if len(sys.argv) > 1 and sys.argv[1] == "--json-rpc":
        # Handle JSON-RPC input from stdin
        import json
        input_data = sys.stdin.read().strip()
        if input_data:
            result = handle_json_rpc_call(input_data)
            print(result)
    else:
        # Run as MCP server
        asyncio.run(main())

if __name__ == "__main__":
    asyncio.run(main())