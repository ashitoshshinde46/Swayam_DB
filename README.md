# SQLite NL to SQL MCP Server

A Model Context Protocol (MCP) server that converts natural language queries to SQL and executes them on a SQLite database using AutoGen 0.7.4 and OpenRouter's DeepSeek model.

## Features

- **Schema Agnostic**: Automatically scans SQLite database schema
- **NL to SQL Conversion**: Uses AI to convert natural language queries to SQL
- **Safe Execution**: Executes generated SQL queries safely
- **MCP Integration**: Provides tools for AI assistants to interact with databases

## Quick Start

### 🚀 One-Command Setup (Recommended)
```bash
cd sqlite-mcp-server
cp .env.example .env
# Edit .env file with your OpenRouter API key
./run_ui.sh
```
Then open http://localhost:8501 in your browser!

The app will **automatically load** the default `hospital_chain_financials.db` database and be ready for queries!

**Alternative: Direct environment variable**
```bash
cd sqlite-mcp-server
export OPENROUTER_API_KEY="your-openrouter-api-key"
./run_ui.sh
```

### 📋 Manual Setup

1. **Install Dependencies**
   ```bash
   python3 -m venv venv
   source venv/bin/activate  # On Windows: venv\Scripts\activate
   pip install -r requirements.txt
   ```

2. **Environment Variables**
   Create a `.env` file or set environment variables:
   ```bash
   export OPENROUTER_API_KEY="your-openrouter-api-key"
   export SQLITE_DB_PATH="../hospital_chain_financials.db"  # Path to your SQLite database
   ```

3. **Configure MCP Settings**
   Add to your MCP settings file (usually `~/.config/Code/User/globalStorage/kilocode.kilo-code/settings/mcp_settings.json`):

   ```json
   {
     "mcpServers": {
       "sqlite-nl-query": {
         "command": "python3",
         "args": ["/path/to/sqlite-mcp-server/server.py"],
         "env": {
           "OPENROUTER_API_KEY": "your-openrouter-api-key",
           "SQLITE_DB_PATH": "/path/to/hospital_chain_financials.db"
         }
       }
     }
   }
   ```

## Running the Server

### Method 1: Via MCP Configuration (Recommended)
Once configured in MCP settings, the server will automatically start when your AI assistant loads. No manual startup required.

### Method 2: Manual Startup
You can also run the server manually for testing:

1. **Activate virtual environment:**
   ```bash
   cd sqlite-mcp-server
   source venv/bin/activate  # On Windows: venv\Scripts\activate
   ```

2. **Set environment variables:**
   ```bash
   export OPENROUTER_API_KEY="your-openrouter-api-key"
   export SQLITE_DB_PATH="../hospital_chain_financials.db"
   ```

3. **Run the server:**
   ```bash
   python3 server.py
   ```

The server will start and listen for MCP connections on stdin/stdout. You should see:
```
SQLite NL to SQL MCP server running on stdio
```

### Method 3: Streamlit Web Interface (Easiest)
For a user-friendly web interface with AI-powered multi-agent processing:

1. **Activate virtual environment:**
   ```bash
   cd sqlite-mcp-server
   source venv/bin/activate  # On Windows: venv\Scripts\activate
   ```

2. **Set environment variables:**
   ```bash
   export OPENROUTER_API_KEY="your-openrouter-api-key"
   ```

3. **Run the Streamlit app:**
   ```bash
   streamlit run streamlit_app.py
   ```

4. **Open your browser** to the URL shown (usually http://localhost:8501)

The app will **automatically load** the default `hospital_chain_financials.db` database and be ready for queries!

## 🤖 AI Multi-Agent Workflow

The system uses multiple specialized AutoGen agents working together:

### Query Processing Agents
1. **🔍 Schema Analyst Agent**: Analyzes database structure and identifies relevant tables/columns
2. **⚡ SQL Generator Agent**: Creates optimized SQL queries based on schema analysis
3. **✅ SQL Validator Agent**: Validates and optimizes generated SQL for correctness
4. **📊 Results Formatter Agent**: Formats query results into readable reports with insights

### Autonomous EDA Agents
1. **📈 KPI Discovery Agent**: Automatically analyzes database schema to identify key performance indicators
2. **🎨 Dashboard Designer Agent**: Creates optimal dashboard layouts based on discovered KPIs
3. **🔧 Dashboard Modifier Agent**: Allows natural language modifications to dashboard configuration
4. **📊 Data Visualization Agent**: Generates appropriate charts and visualizations for KPIs

### Single-Click Query Execution

The web interface provides:
- **🚀 Auto-Database Loading**: Automatically loads the default hospital database
- **🔄 Database Switching**: Easy upload option to switch to different databases
- **📊 Schema Viewer**: View database structure with expandable details
- **NL Query Input**: Enter natural language queries
- **🚀 One-Button Execution**: Single button triggers the entire AI workflow
- **🤖 AI Progress Tracking**: See each agent working through the process
- **📊 Smart Results**: AI-formatted reports with insights and summaries
- **📋 Raw Data Tables**: Detailed tabular results with all 10 hospitals
- **💡 Example Queries**: Built-in suggestions for common query patterns

### Autonomous Dashboard Generation

The system can automatically:
- **🔍 Analyze Database Schema**: Understand table relationships and data types
- **📊 Generate KPIs**: Identify relevant metrics based on healthcare/business context
- **📈 Create Visualizations**: Build charts and graphs for data insights
- **🎨 Design Layout**: Optimize dashboard layout for best user experience
- **✏️ Allow Modifications**: Accept natural language commands to modify dashboards

### Advanced Multi-Agent System

The system uses a **sophisticated multi-agent architecture** with **Group Chat and Chat Manager** coordinating multiple specialized agents:

#### 🤖 Specialized Agents Working Together:

1. **👨‍💼 Domain Expert Agent**: Analyzes database schema to automatically infer business domain
2. **📊 KPI Generator Agent**: Creates relevant performance indicators based on domain
3. **🔍 SQL Validator Agent**: Ensures query correctness and optimization
4. **📈 Data Analyst Agent**: Provides insights and business context
5. **🎨 Dashboard Designer Agent**: Creates optimal visual layouts

#### 🔄 Multi-Agent Workflow:
```
User Request → Group Chat Manager → Domain Inference → KPI Generation → SQL Validation → Data Analysis → Dashboard Design → Final Report
```

#### 🎯 Key Features:

- **🎯 Domain-Agnostic**: Automatically detects healthcare, retail, finance, education, manufacturing, or general business domains
- **✅ Quality Assurance**: Multiple agents validate each other's work for accuracy
- **🤝 Collaborative Intelligence**: Agents work together like a professional analytics team
- **📝 Conversation Tracking**: See detailed agent coordination and decision-making
- **🔍 Schema-Aware**: All KPIs are validated against actual database tables and columns
- **📊 Full Dataset Analysis**: KPIs are computed on the complete dataset (no sampling)
- **🎨 Smart Visualizations**: Charts are automatically generated based on KPI data types

#### 🏥 Healthcare Domain Detection:
The system automatically recognizes healthcare databases by identifying tables like:
- `Hospitals`, `Financial_Statements`, `Operational_Performance`
- `Revenue_Cycle_Metrics`, `Cost_Management`

And generates relevant KPIs like:
- Total hospitals and bed capacity
- Financial performance across all facilities
- Operational efficiency metrics
- Revenue cycle and cost management analytics

### Dashboard Features

- **🎯 Auto-Generated KPIs**: Healthcare-specific metrics like patient counts, revenue, bed occupancy
- **📊 Interactive Charts**: Bar charts, line graphs, pie charts using Plotly
- **📋 KPI Cards**: Beautiful metric cards with trend indicators
- **🔧 NL Dashboard Editor**: Modify dashboards using natural language
- **💾 Export Configuration**: Save and share dashboard setups

### Method 4: Direct Testing
Test the components individually:

```bash
# Test schema scanning
python3 -c "
from schema_scanner import SchemaScanner
scanner = SchemaScanner('../hospital_chain_financials.db')
print(scanner.get_schema_text())
"

# Test NL to SQL conversion
python3 -c "
from nl_to_sql import NLToSQLConverter
converter = NLToSQLConverter('Test schema', 'your-api-key')
# Note: Requires valid API key for actual conversion
"
```

## Usage

Once configured, the MCP server provides these tools:

### `execute_nl_query`
Convert and execute a natural language query.

**Parameters:**
- `query` (string): Natural language description of the query

**Example:**
```
"Show me all patients with diabetes"
"Find total revenue by department"
"List all doctors and their specializations"
```

### `get_database_schema`
Get the current database schema information.

**Returns:** Text description of all tables and columns

## Architecture

- **server.py**: Main MCP server with tool definitions
- **schema_scanner.py**: Scans SQLite database schema
- **nl_to_sql.py**: AutoGen-based NL to SQL conversion
- **sql_executor.py**: Safe SQL execution

## Requirements

- Python 3.8+
- SQLite database file
- OpenRouter API key (for DeepSeek model)
- AutoGen 0.7.4

## Security Notes

- Generated SQL is executed directly - ensure proper access controls
- Use read-only database connections for production
- Validate API keys and database paths

## Troubleshooting

1. **Import Errors**: Ensure virtual environment is activated
2. **Database Connection**: Verify SQLITE_DB_PATH points to valid SQLite file
3. **API Key**: Check OPENROUTER_API_KEY is set correctly
4. **Schema Scan**: Ensure database file has proper permissions