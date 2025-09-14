#!/usr/bin/env python3

import streamlit as st
import os
import json
import pandas as pd
from pathlib import Path
import tempfile
from dotenv import load_dotenv

from schema_scanner import SchemaScanner
from sql_executor import SQLExecutor
from nl_to_sql import NLToSQLConverter
from advanced_eda_agents import AdvancedEDAAgent
from dashboard_renderer import DashboardRenderer

# Load environment variables from .env file
load_dotenv()

# Page configuration
st.set_page_config(
    page_title="SQLite AI Analytics Platform",
    page_icon="🗄️",
    layout="wide"
)

# Initialize session state
if 'db_path' not in st.session_state:
    st.session_state.db_path = None
if 'schema_text' not in st.session_state:
    st.session_state.schema_text = None
if 'nl_converter' not in st.session_state:
    st.session_state.nl_converter = None
if 'sql_executor' not in st.session_state:
    st.session_state.sql_executor = None
if 'advanced_eda_agent' not in st.session_state:
    st.session_state.advanced_eda_agent = None
if 'dashboard_renderer' not in st.session_state:
    st.session_state.dashboard_renderer = None
if 'kpi_data' not in st.session_state:
    st.session_state.kpi_data = None
if 'dashboard_layout' not in st.session_state:
    st.session_state.dashboard_layout = None
if 'generated_sql' not in st.session_state:
    st.session_state.generated_sql = None
if 'last_result' not in st.session_state:
    st.session_state.last_result = None
if 'formatted_report' not in st.session_state:
    st.session_state.formatted_report = None

def load_database(db_path):
    """Load database and initialize components."""
    try:
        # Initialize components
        schema_scanner = SchemaScanner(db_path)
        schema_text = schema_scanner.get_schema_text()
        sql_executor = SQLExecutor(db_path)

        # Get OpenRouter API key
        api_key = os.getenv("OPENROUTER_API_KEY")
        if not api_key:
            st.error("❌ OpenRouter API key not found!")
            st.info("Please set the API key using one of these methods:")

            col1, col2 = st.columns(2)

            with col1:
                st.markdown("**Method 1: .env file**")
                st.code("""
# Create .env file in project root
OPENROUTER_API_KEY=your-api-key-here
                """, language="bash")

            with col2:
                st.markdown("**Method 2: Environment variable**")
                st.code("export OPENROUTER_API_KEY='your-api-key-here'")

            st.markdown("**Method 3: Streamlit secrets**")
            st.code("""
# Create .streamlit/secrets.toml
OPENROUTER_API_KEY = "your-api-key-here"
            """, language="toml")

            st.markdown("[🔑 Get your API key from OpenRouter](https://openrouter.ai/)")
            return False

        nl_converter = NLToSQLConverter(schema_text, api_key)
        advanced_eda_agent = AdvancedEDAAgent(schema_text, db_path, api_key)
        dashboard_renderer = DashboardRenderer()

        # Store in session state
        st.session_state.db_path = db_path
        st.session_state.schema_text = schema_text
        st.session_state.nl_converter = nl_converter
        st.session_state.sql_executor = sql_executor
        st.session_state.advanced_eda_agent = advanced_eda_agent
        st.session_state.dashboard_renderer = dashboard_renderer

        return True
    except Exception as e:
        st.error(f"Error loading database: {e}")
        return False

def initialize_default_database():
    """Initialize the default database on app startup."""
    default_db_path = "../hospital_chain_financials.db"

    # Check if default database exists
    if os.path.exists(default_db_path):
        if not st.session_state.db_path:  # Only load if not already loaded
            with st.spinner("🔄 Loading default database..."):
                if load_database(default_db_path):
                    st.success("✅ Default database loaded successfully!")
                    return True
    else:
        st.warning(f"⚠️ Default database not found at: {default_db_path}")
        st.info("Please upload a SQLite database file to continue.")

    return False

def main():
    st.title("🗄️ SQLite AI Analytics Platform")
    st.markdown("**Multi-Agent AI System for Database Analysis, Querying, and Dashboard Generation**")

    # Initialize default database automatically
    db_initialized = initialize_default_database()

    # Sidebar for database info and upload option
    with st.sidebar:
        st.header("📊 Database Status")

        if st.session_state.db_path:
            st.success("✅ Database Connected")
            st.code(f"Path: {st.session_state.db_path}")

            # Show database info
            if st.session_state.schema_text:
                with st.expander("🔍 View Schema"):
                    st.code(st.session_state.schema_text, language="sql")

            # Option to upload a different database
            st.subheader("🔄 Switch Database")
            uploaded_file = st.file_uploader(
                "Upload new SQLite database",
                type=['db', 'sqlite', 'sqlite3'],
                help="Upload a different SQLite database file to analyze"
            )

            if uploaded_file is not None:
                # Save uploaded file temporarily
                with tempfile.NamedTemporaryFile(delete=False, suffix='.db') as tmp_file:
                    tmp_file.write(uploaded_file.read())
                    new_db_path = tmp_file.name

                if st.button("🔄 Load New Database"):
                    with st.spinner("🔄 Loading new database..."):
                        # Clear existing session state
                        for key in ['kpi_data', 'dashboard_layout', 'generated_sql', 'last_result', 'formatted_report']:
                            if key in st.session_state:
                                del st.session_state[key]

                        if load_database(new_db_path):
                            st.success(f"✅ Switched to: {uploaded_file.name}")
                            st.rerun()
        else:
            st.warning("❌ No database loaded")
            uploaded_file = st.file_uploader("Upload SQLite database", type=['db', 'sqlite', 'sqlite3'])

            if uploaded_file is not None:
                # Save uploaded file temporarily
                with tempfile.NamedTemporaryFile(delete=False, suffix='.db') as tmp_file:
                    tmp_file.write(uploaded_file.read())
                    db_path = tmp_file.name

                if st.button("📥 Load Database"):
                    if load_database(db_path):
                        st.success(f"✅ Database loaded: {uploaded_file.name}")
                        st.rerun()

    # Main content area with tabs
    if not st.session_state.db_path:
        st.info("👆 Please upload a SQLite database file to get started.")
        return

    # Create tabs
    tab1, tab2, tab3 = st.tabs(["🔍 Query Database", "📊 AI Dashboard", "🎨 Dashboard Editor"])

    # Tab 1: Query Database
    with tab1:
        render_query_interface()

    # Tab 2: AI Dashboard
    with tab2:
        render_dashboard_interface()

    # Tab 3: Dashboard Editor
    with tab3:
        render_dashboard_editor()

def render_query_interface():
    """Render the natural language query interface."""
    st.header("🔍 Natural Language Query")

    # Query input
    query = st.text_area(
        "Enter your natural language query:",
        placeholder="e.g., Show me all patients with diabetes, Find total revenue by department",
        height=100
    )

    # Single execute button
    if st.button("🚀 Execute Query", type="primary", use_container_width=True):
        if not query.strip():
            st.error("Please enter a query")
            return

        with st.spinner("🤖 AI Agents analyzing query..."):
            try:
                # Step 1: Multi-agent processing (schema analysis, SQL generation, validation)
                sql_query = st.session_state.nl_converter.process_query(query.strip())
                st.session_state.generated_sql = sql_query

                # Step 2: Execute the query
                with st.spinner("⚡ Executing SQL query..."):
                    try:
                        # Debug: Check if sql_executor exists
                        if st.session_state.sql_executor is None:
                            st.error("❌ Database executor not initialized!")
                            st.error("Please reload the database.")
                            return

                        if sql_query.upper().strip().startswith(('SELECT', 'PRAGMA')):
                            result = st.session_state.sql_executor.execute_query(sql_query)
                        else:
                            result = st.session_state.sql_executor.execute_update(sql_query)

                        # Debug: Check if result is None
                        if result is None:
                            st.error("❌ SQL execution returned None!")
                            st.error("This usually means there's a database connection issue.")
                            st.error(f"SQL Query: {sql_query}")
                            st.error(f"Database path: {st.session_state.db_path}")
                            return

                        # Debug: Check result structure
                        if not isinstance(result, dict):
                            st.error(f"❌ SQL execution returned unexpected type: {type(result)}")
                            st.error(f"Result: {result}")
                            return

                        st.session_state.last_result = result

                        if result.get('success', False):
                            st.success("✅ Query executed successfully!")

                            # Step 3: Format results with AI
                            if 'rows' in result and result['rows']:
                                with st.spinner("📊 Formatting results..."):
                                    try:
                                        formatted_report = st.session_state.nl_converter.format_results(result)
                                        st.session_state.formatted_report = formatted_report
                                    except Exception as format_e:
                                        st.warning(f"⚠️ AI formatting failed: {format_e}")
                                        st.session_state.formatted_report = None
                        else:
                            st.error(f"❌ Query failed: {result.get('error', 'Unknown error')}")

                    except Exception as exec_e:
                        st.error(f"❌ Error during SQL execution: {exec_e}")
                        st.error("This might be due to database connection issues or invalid SQL.")
                        st.error(f"SQL Query: {sql_query}")

            except Exception as e:
                st.error(f"❌ Error processing query: {e}")
                return

    # Display generated SQL
    if hasattr(st.session_state, 'generated_sql'):
        st.subheader("🤖 Generated SQL")
        st.code(st.session_state.generated_sql, language="sql")

    # Display results
    if hasattr(st.session_state, 'last_result') and st.session_state.last_result is not None:
        result = st.session_state.last_result

        # Check if result is a valid dictionary
        if not isinstance(result, dict):
            st.error(f"❌ Invalid result format: {type(result)}")
            st.error(f"Result: {result}")
            return

        st.subheader("📊 Query Results")

        if result.get('success', False):
            if 'rows' in result and result['rows']:
                # Show AI-formatted report if available
                if hasattr(st.session_state, 'formatted_report'):
                    with st.expander("📋 AI-Generated Report", expanded=True):
                        st.markdown(st.session_state.formatted_report)

                # Show data table
                st.subheader("📋 Raw Data")
                df = pd.DataFrame(result['rows'])
                st.dataframe(df, use_container_width=True)
                st.info(f"📈 Returned {result['row_count']} rows with {len(result['columns'])} columns")

                # Show raw JSON (collapsed by default)
                with st.expander("🔧 View Raw JSON"):
                    st.json(result)
            elif 'affected_rows' in result:
                st.success(f"✅ Query completed successfully. Affected rows: {result['affected_rows']}")
            else:
                st.info("✅ Query executed successfully (no data returned)")
        else:
            st.error(f"❌ Query failed: {result['error']}")
            if 'sql' in result:
                st.code(f"Failed SQL: {result['sql']}")

    # Example queries
    with st.expander("💡 Example Queries"):
        st.markdown("""
        Try these example queries:

        - **Simple queries:**
          - Show all patients
          - List all doctors
          - Find all departments

        - **Filtered queries:**
          - Show patients older than 50
          - Find doctors in cardiology department
          - List appointments for today

        - **Aggregate queries:**
          - Count total patients
          - Find average patient age
          - Show total revenue by department

        - **Complex queries:**
          - Show patients with diabetes and their doctors
          - Find departments with more than 10 doctors
          - List patients who had appointments last month
        """)

def render_dashboard_interface():
    """Render the AI-generated dashboard interface."""
    st.header("📊 AI-Generated Dashboard")

    # Dashboard generation with advanced multi-agent system
    if st.button("🚀 Generate AI Dashboard with Multi-Agent Analysis", type="primary", use_container_width=True):
        with st.spinner("🤖 Multi-agent system analyzing database and generating comprehensive KPIs..."):
            try:
                # Use advanced multi-agent system
                analysis_result = st.session_state.advanced_eda_agent.run_advanced_eda_analysis()

                if 'error' in analysis_result:
                    st.error(f"Failed to generate dashboard: {analysis_result['error']}")
                else:
                    # Extract KPIs and layout from advanced analysis
                    st.session_state.kpi_data = analysis_result.get('kpis', {})
                    st.session_state.dashboard_layout = analysis_result.get('dashboard_layout', {})

                    # Show conversation summary
                    with st.expander("🤖 Multi-Agent Conversation Summary"):
                        for item in analysis_result.get('conversation_summary', []):
                            st.write(f"**{item['agent']}:** {item['message']}")

                    st.success("✅ Advanced multi-agent analysis completed!")
                    st.rerun()

            except Exception as e:
                st.error(f"❌ Error generating dashboard: {e}")

    # Display dashboard if available
    if st.session_state.kpi_data and st.session_state.dashboard_layout:
        st.session_state.dashboard_renderer.render_dashboard(
            st.session_state.kpi_data,
            st.session_state.dashboard_layout
        )

        # Export functionality
        st.session_state.dashboard_renderer.export_dashboard_config(
            st.session_state.kpi_data,
            st.session_state.dashboard_layout
        )
    else:
        st.info("🎯 Click 'Generate AI Dashboard' to create an automated dashboard with KPIs and visualizations based on your database schema.")

def render_dashboard_editor():
    """Render the dashboard editor interface."""
    st.header("🎨 Dashboard Editor")
    st.markdown("Modify your dashboard using natural language commands")

    if not st.session_state.kpi_data:
        st.warning("Please generate a dashboard first in the 'AI Dashboard' tab")
        return

    # Current dashboard summary
    st.subheader("Current Dashboard")
    st.info(f"📊 {len(st.session_state.kpi_data)} KPIs loaded")

    # NL modification interface
    modification_request = st.text_area(
        "Describe how you want to modify the dashboard:",
        placeholder="e.g., Add a chart showing revenue by department, Remove the bed occupancy KPI, Add a new metric for patient satisfaction",
        height=100
    )

    if st.button("🔄 Apply Modifications", type="secondary"):
        if modification_request.strip():
            with st.spinner("🤖 AI is analyzing your modification request..."):
                try:
                    # Apply modifications using EDA agent
                    modifications = st.session_state.eda_agent.modify_dashboard_via_nl(
                        modification_request.strip(),
                        st.session_state.kpi_data
                    )

                    if 'error' in modifications:
                        st.error(f"Failed to apply modifications: {modifications['error']}")
                    else:
                        st.success("✅ Dashboard modifications applied!")
                        st.json(modifications)

                except Exception as e:
                    st.error(f"❌ Error applying modifications: {e}")
        else:
            st.warning("Please enter a modification request")

    # Manual KPI management
    with st.expander("🔧 Manual KPI Management"):
        st.subheader("Add Custom KPI")

        with st.form("add_kpi_form"):
            kpi_name = st.text_input("KPI Name")
            kpi_description = st.text_area("Description")
            kpi_query = st.text_area("SQL Query")
            kpi_category = st.selectbox("Category", ["Patient Metrics", "Financial Metrics", "Operational Metrics", "Quality Metrics", "Custom Metrics"])

            if st.form_submit_button("Add KPI"):
                if kpi_name and kpi_query:
                    # Add to KPI data
                    st.session_state.kpi_data[kpi_name] = {
                        'description': kpi_description,
                        'query': kpi_query,
                        'category': kpi_category
                    }
                    st.success(f"✅ KPI '{kpi_name}' added!")
                    st.rerun()
                else:
                    st.error("Please provide both KPI name and SQL query")

if __name__ == "__main__":
    main()