#!/usr/bin/env python3

import autogen
from autogen import ConversableAgent, UserProxyAgent, GroupChat, GroupChatManager
import pandas as pd
import json
import re
from typing import Dict, List, Any
import sqlite3
import subprocess
import sys

class AdvancedEDAAgent:
    def __init__(self, schema_text: str, db_path: str, api_key: str):
        self.schema_text = schema_text
        self.db_path = db_path
        self.api_key = api_key

        # Configure LLM
        self.llm_config = {
            "model": "deepseek/deepseek-chat-v3.1:free",
            "api_key": api_key,
            "base_url": "https://openrouter.ai/api/v1"
        }

        # MCP server path for tool calling
        self.mcp_server_path = "server.py"

    def execute_query_via_mcp(self, query: str) -> Dict[str, Any]:
        """Execute a query using MCP server tool calling."""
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
                        "query": query
                    }
                }
            }

            # For now, simulate MCP server call by running the server directly
            # In production, this would connect to a running MCP server
            try:
                # Set environment variables for the subprocess
                env = os.environ.copy()
                env["OPENROUTER_API_KEY"] = self.api_key
                env["SQLITE_DB_PATH"] = self.db_path

                # Run MCP server as subprocess and send tool call
                cmd = ["python3", self.mcp_server_path]
                process = subprocess.Popen(
                    cmd,
                    stdin=subprocess.PIPE,
                    stdout=subprocess.PIPE,
                    stderr=subprocess.PIPE,
                    text=True,
                    env=env,
                    cwd=os.path.dirname(self.mcp_server_path) if os.path.dirname(self.mcp_server_path) else None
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
            return self._execute_kpi_query(query)

        except Exception as e:
            return {
                'success': False,
                'error': f'MCP execution failed: {e}',
                'query': query
            }

    def run_advanced_eda_analysis(self) -> Dict[str, Any]:
        """Run advanced EDA analysis using multi-agent group chat."""
        try:
            # Create specialized agents
            domain_expert = self._create_domain_expert_agent()
            kpi_generator = self._create_kpi_generator_agent()
            sql_validator = self._create_sql_validator_agent()
            data_analyst = self._create_data_analyst_agent()
            dashboard_designer = self._create_dashboard_designer_agent()

            # Create user proxy
            user_proxy = UserProxyAgent(
                name="user_proxy",
                system_message="A human user who wants to analyze their database and create dashboards.",
                code_execution_config=False,
                human_input_mode="NEVER",
            )

            # Create group chat
            group_chat = GroupChat(
                agents=[user_proxy, domain_expert, kpi_generator, sql_validator, data_analyst, dashboard_designer],
                messages=[],
                max_round=15,
                speaker_selection_method="round_robin",
                allow_repeat_speaker=False,
            )

            # Create chat manager
            chat_manager = GroupChatManager(
                groupchat=group_chat,
                llm_config=self.llm_config,
            )

            # Start the analysis
            analysis_request = f"""
            Please analyze this database and create a comprehensive dashboard:

            Database Schema:
            {self.schema_text}

            Tasks:
            1. Domain Expert: Infer the business domain and key metrics
            2. KPI Generator: Create relevant KPIs for this domain
            3. SQL Validator: Validate all SQL queries against the schema
            4. Data Analyst: Analyze the KPI data and provide insights
            5. Dashboard Designer: Create an optimal dashboard layout

            Please work together to create a complete analysis and dashboard.
            """

            # Initiate the group chat
            user_proxy.initiate_chat(
                chat_manager,
                message=analysis_request,
            )

            # Extract results from the conversation
            return self._extract_results_from_group_chat(group_chat.messages)

        except Exception as e:
            return {'error': f'Advanced EDA analysis failed: {str(e)}'}

    def _create_domain_expert_agent(self) -> ConversableAgent:
        """Create domain expert agent."""
        return ConversableAgent(
            name="domain_expert",
            system_message=f"""You are a domain expert who analyzes database schemas to understand business domains.

Database Schema:
{self.schema_text}

Your role:
1. Analyze table and column names to infer the business domain
2. Identify key business entities and relationships
3. Determine what industry/sector this database represents
4. Suggest relevant KPIs and metrics for this domain
5. Provide context about typical analytics needs for this domain

Be specific about the domain and provide actionable insights.""",
            llm_config=self.llm_config,
            human_input_mode="NEVER",
        )

    def _create_kpi_generator_agent(self) -> ConversableAgent:
        """Create KPI generator agent."""
        return ConversableAgent(
            name="kpi_generator",
            system_message=f"""You are a KPI generation expert who creates relevant performance indicators that can be charted.

Database Schema:
{self.schema_text}

Your role:
1. Based on domain analysis, create 8-12 relevant KPIs
2. Each KPI must include: name, description, SQL query, category
3. CRITICAL: Create queries that return MULTIPLE ROWS for chartable data
4. Use JOINs to combine hospital names with metrics for meaningful charts
5. Focus on comparative metrics (by hospital, by time, by category)
6. Ensure SQL queries use correct table/column names from schema

Examples of GOOD chartable KPIs:
- Revenue by hospital: SELECT h.hospital_name, fs.total_revenue FROM Hospitals h JOIN Financial_Statements fs ON h.hospital_id = fs.hospital_id ORDER BY fs.total_revenue DESC
- Occupancy by hospital: SELECT h.hospital_name, op.occupancy_rate FROM Hospitals h JOIN Operational_Performance op ON h.hospital_id = op.hospital_id ORDER BY op.occupancy_rate DESC

Examples of BAD single-value KPIs:
- Total revenue: SELECT SUM(total_revenue) FROM Financial_Statements (returns 1 row)
- Average occupancy: SELECT AVG(occupancy_rate) FROM Operational_Performance (returns 1 row)

Format KPIs as JSON with this structure:
{{
    "kpi_name": {{
        "description": "What this KPI measures",
        "query": "SELECT hospital_name, metric_value FROM table1 JOIN table2 ORDER BY metric_value DESC",
        "category": "Financial/Operational/Quality/etc"
    }}
}}""",
            llm_config=self.llm_config,
            human_input_mode="NEVER",
        )

    def _create_sql_validator_agent(self) -> ConversableAgent:
        """Create SQL validator agent."""
        return ConversableAgent(
            name="sql_validator",
            system_message=f"""You are a SQL validation expert who ensures query correctness.

Database Schema:
{self.schema_text}

Your role:
1. Review all SQL queries for syntax correctness
2. Verify table and column names exist in schema
3. Check for proper JOIN conditions and WHERE clauses
4. Validate aggregate functions and GROUP BY usage
5. Ensure queries are optimized and follow best practices
6. Flag any potential performance issues

Provide detailed feedback on each query's validity and suggest improvements.""",
            llm_config=self.llm_config,
            human_input_mode="NEVER",
        )

    def _create_data_analyst_agent(self) -> ConversableAgent:
        """Create data analyst agent."""
        return ConversableAgent(
            name="data_analyst",
            system_message="""You are a data analyst who interprets KPI results and provides insights.

Your role:
1. Analyze KPI values and identify trends/patterns
2. Provide business context and interpretation
3. Suggest additional metrics that might be valuable
4. Identify potential data quality issues
5. Recommend actions based on KPI values
6. Create narrative summaries of the analysis

Focus on actionable insights that help business decision-making.""",
            llm_config=self.llm_config,
            human_input_mode="NEVER",
        )

    def _create_dashboard_designer_agent(self) -> ConversableAgent:
        """Create dashboard designer agent."""
        return ConversableAgent(
            name="dashboard_designer",
            system_message="""You are a dashboard design expert who creates optimal layouts.

Your role:
1. Design dashboard layout based on KPI types and importance
2. Group related KPIs together logically
3. Choose appropriate chart types for each KPI
4. Consider user experience and information hierarchy
5. Suggest color schemes and styling
6. Optimize for different screen sizes

Create a JSON layout specification that includes:
- KPI card arrangements
- Chart types and configurations
- Layout organization by business area
- Responsive design considerations""",
            llm_config=self.llm_config,
            human_input_mode="NEVER",
        )

    def _extract_results_from_group_chat(self, messages: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Extract analysis results from group chat messages."""
        results = {
            'domain_analysis': '',
            'kpis': {},
            'validation_results': '',
            'insights': '',
            'dashboard_layout': {},
            'conversation_summary': []
        }

        # Parse messages to extract structured results
        for message in messages:
            sender = message.get('name', '')
            content = message.get('content', '')

            # Store conversation summary
            results['conversation_summary'].append({
                'agent': sender,
                'message': content[:200] + '...' if len(content) > 200 else content
            })

            # Extract domain analysis
            if sender == 'domain_expert':
                results['domain_analysis'] += content + '\n'

            # Extract KPIs
            elif sender == 'kpi_generator':
                try:
                    # Try to parse JSON from the message
                    json_match = re.search(r'\{.*\}', content, re.DOTALL)
                    if json_match:
                        kpi_data = json.loads(json_match.group())
                        results['kpis'].update(kpi_data)
                except:
                    pass

            # Extract validation results
            elif sender == 'sql_validator':
                results['validation_results'] += content + '\n'

            # Extract insights
            elif sender == 'data_analyst':
                results['insights'] += content + '\n'

            # Extract dashboard layout
            elif sender == 'dashboard_designer':
                try:
                    json_match = re.search(r'\{.*\}', content, re.DOTALL)
                    if json_match:
                        layout_data = json.loads(json_match.group())
                        results['dashboard_layout'].update(layout_data)
                except:
                    pass

        # Execute the KPIs to get actual data using MCP tool calling
        if results['kpis']:
            executed_kpis = {}
            for kpi_name, kpi_info in results['kpis'].items():
                if isinstance(kpi_info, dict) and 'query' in kpi_info:
                    try:
                        # Use MCP tool calling for query execution
                        result = self.execute_query_via_mcp(kpi_info['query'])
                        executed_kpis[kpi_name] = {
                            'result': result,  # Store full result for chart rendering
                            'query': kpi_info['query'],
                            'description': kpi_info.get('description', ''),
                            'category': kpi_info.get('category', 'General')
                        }
                    except Exception as e:
                        executed_kpis[kpi_name] = {
                            'error': str(e),
                            'query': kpi_info['query'],
                            'description': kpi_info.get('description', ''),
                            'category': kpi_info.get('category', 'General')
                        }
            results['kpis'] = executed_kpis

        # Create default dashboard layout if none was generated
        if not results['dashboard_layout']:
            results['dashboard_layout'] = self._create_default_layout(results['kpis'])

        return results

    def _execute_kpi_query(self, query: str) -> Dict[str, Any]:
        """Execute a KPI query and return results."""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()

            cursor.execute(query)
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
                'query': query
            }

    def _create_default_layout(self, kpi_data: Dict[str, Any]) -> Dict[str, Any]:
        """Create a default dashboard layout."""
        valid_kpis = [k for k, v in kpi_data.items() if 'error' not in v]
        kpi_names = valid_kpis[:6]

        charts = []
        for kpi_name in valid_kpis[:3]:
            charts.append({
                'type': 'indicator',
                'kpi': kpi_name,
                'title': f'{kpi_name.replace("_", " ").title()}'
            })

        return {
            'layout': [
                {'type': 'kpi_cards', 'kpis': kpi_names[:3]},
                {'type': 'kpi_cards', 'kpis': kpi_names[3:]},
                {'type': 'charts', 'charts': charts}
            ],
            'theme': 'light',
            'columns': 3
        }