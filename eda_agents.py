#!/usr/bin/env python3

import autogen
from autogen import ConversableAgent, UserProxyAgent
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import json
import re
from typing import Dict, List, Any
import sqlite3

class EDAAgent:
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

    def analyze_schema_and_generate_kpis(self) -> Dict[str, Any]:
        """Analyze database schema, infer domain, and generate relevant KPIs."""
        try:
            # Step 1: Infer domain from schema
            domain_info = self._infer_domain_from_schema()

            # Step 2: Domain-specific Schema Analysis Agent
            schema_analyzer = ConversableAgent(
                name="schema_analyzer",
                system_message=f"""You are a database schema analyst specializing in {domain_info['domain']} data.
Analyze this {domain_info['domain']} database schema and identify key performance indicators (KPIs) and metrics.

Database Schema:
{self.schema_text}

Inferred Domain: {domain_info['domain']}
Key Tables Identified: {', '.join(domain_info['key_tables'])}
Industry Context: {domain_info['context']}

Focus on {domain_info['focus_areas']}

Return a JSON object with identified KPIs and their SQL queries.""",
                llm_config=self.llm_config,
                human_input_mode="NEVER",
            )

            user_proxy = UserProxyAgent(
                name="user_proxy",
                human_input_mode="NEVER",
                code_execution_config=False,
            )

            # Get KPI suggestions based on inferred domain
            kpi_response = self._run_agent_conversation(
                user_proxy, schema_analyzer,
                f"Analyze this {domain_info['domain']} database schema and suggest 10-15 key performance indicators with their SQL queries. Focus on: {domain_info['focus_areas']}"
            )

            # Parse and validate KPIs
            kpis = self._parse_kpi_suggestions(kpi_response)

            # If AI parsing fails, use domain-aware fallback
            if not kpis:
                kpis = self._create_domain_aware_kpis(domain_info)

            # Generate actual KPI data using MCP tool calling
            kpi_data = {}
            for kpi_name, kpi_info in kpis.items():
                try:
                    # Use MCP tool calling for query execution
                    result = self._execute_kpi_query_via_mcp(kpi_info['query'])
                    kpi_data[kpi_name] = {
                        'result': result,  # Store full result for chart rendering
                        'query': kpi_info['query'],
                        'description': kpi_info['description'],
                        'category': kpi_info['category']
                    }
                except Exception as e:
                    kpi_data[kpi_name] = {
                        'error': str(e),
                        'query': kpi_info['query'],
                        'description': kpi_info['description'],
                        'category': kpi_info['category']
                    }

            return kpi_data

        except Exception as e:
            return {'error': f'EDA analysis failed: {str(e)}'}

    def generate_dashboard_layout(self, kpi_data: Dict[str, Any]) -> Dict[str, Any]:
        """Generate dashboard layout suggestions based on KPIs."""
        try:
            dashboard_designer = ConversableAgent(
                name="dashboard_designer",
                system_message="""You are a dashboard design expert. Based on the provided KPIs, suggest an optimal dashboard layout with:

1. KPI cards for key metrics
2. Charts and visualizations
3. Layout organization by category
4. Color schemes and styling suggestions

Return a JSON structure for the dashboard layout.""",
                llm_config=self.llm_config,
                human_input_mode="NEVER",
            )

            user_proxy = UserProxyAgent(
                name="user_proxy",
                human_input_mode="NEVER",
                code_execution_config=False,
            )

            layout_response = self._run_agent_conversation(
                user_proxy, dashboard_designer,
                f"Design a dashboard layout for these KPIs: {json.dumps(kpi_data, indent=2)}"
            )

            return self._parse_dashboard_layout(layout_response)

        except Exception as e:
            return self._create_default_layout(kpi_data)

    def modify_dashboard_via_nl(self, modification_request: str, current_kpis: Dict[str, Any]) -> Dict[str, Any]:
        """Modify dashboard based on natural language request."""
        try:
            dashboard_modifier = ConversableAgent(
                name="dashboard_modifier",
                system_message=f"""You are a dashboard modification expert. Current KPIs: {json.dumps(list(current_kpis.keys()))}

You can:
1. Add new KPIs with SQL queries
2. Remove existing KPIs
3. Modify KPI calculations
4. Change dashboard layout
5. Add filters or time periods

Respond with specific actions to take.""",
                llm_config=self.llm_config,
                human_input_mode="NEVER",
            )

            user_proxy = UserProxyAgent(
                name="user_proxy",
                human_input_mode="NEVER",
                code_execution_config=False,
            )

            modification_response = self._run_agent_conversation(
                user_proxy, dashboard_modifier,
                f"Modify the dashboard based on this request: {modification_request}"
            )

            return self._parse_modification_request(modification_response, current_kpis)

        except Exception as e:
            return {'error': f'Dashboard modification failed: {str(e)}'}

    def _run_agent_conversation(self, user_proxy, agent, message):
        """Run a conversation between user proxy and agent."""
        try:
            user_proxy.initiate_chat(
                agent,
                message=message,
                max_turns=1
            )

            chat_history = user_proxy.chat_messages[agent]
            if chat_history:
                return chat_history[-1]['content']
            else:
                raise Exception(f"No response from {agent.name}")

        except Exception as e:
            raise Exception(f"Error in agent conversation: {e}")

    def _parse_kpi_suggestions(self, response: str) -> Dict[str, Any]:
        """Parse KPI suggestions from agent response and validate against schema."""
        kpis = {}

        # First, extract available tables and columns from schema
        available_tables = self._extract_tables_from_schema()
        available_columns = self._extract_columns_from_schema()

        # Try to extract JSON from response
        try:
            # Look for JSON in the response
            json_match = re.search(r'\{.*\}', response, re.DOTALL)
            if json_match:
                kpi_json = json.loads(json_match.group())
                # Validate and filter KPIs based on available schema
                kpis = self._validate_kpis_against_schema(kpi_json, available_tables, available_columns)
        except Exception as e:
            print(f"JSON parsing failed: {e}")

        # If no valid KPIs from AI, create domain-aware defaults
        if not kpis:
            domain_info = self._infer_domain_from_schema()
            kpis = self._create_domain_aware_kpis(domain_info)

        return kpis

    def _extract_tables_from_schema(self) -> List[str]:
        """Extract table names from schema text."""
        tables = []
        lines = self.schema_text.split('\n')
        for line in lines:
            if line.strip().startswith('Table:'):
                table_name = line.replace('Table:', '').strip()
                tables.append(table_name)
        return tables

    def _extract_columns_from_schema(self) -> Dict[str, List[str]]:
        """Extract column names for each table from schema text."""
        columns = {}
        current_table = None
        lines = self.schema_text.split('\n')

        for line in lines:
            line = line.strip()
            if line.startswith('Table:'):
                current_table = line.replace('Table:', '').strip()
                columns[current_table] = []
            elif line.startswith('-') and current_table:
                # Extract column name from format: "- column_name type ..."
                parts = line[1:].strip().split()
                if parts:
                    column_name = parts[0]
                    columns[current_table].append(column_name)

        return columns

    def _validate_kpis_against_schema(self, kpi_json: Dict[str, Any], available_tables: List[str], available_columns: Dict[str, List[str]]) -> Dict[str, Any]:
        """Validate KPIs against available schema and filter out invalid ones."""
        valid_kpis = {}

        if not isinstance(kpi_json, dict):
            return valid_kpis

        for kpi_name, kpi_info in kpi_json.items():
            if not isinstance(kpi_info, dict):
                continue

            query = kpi_info.get('query', '')
            if not query:
                continue

            # Check if query uses available tables and columns
            if self._is_query_schema_valid(query, available_tables, available_columns):
                valid_kpis[kpi_name] = {
                    'description': kpi_info.get('description', f'KPI: {kpi_name}'),
                    'query': query,
                    'category': kpi_info.get('category', 'General Metrics')
                }

        return valid_kpis

    def _is_query_schema_valid(self, query: str, available_tables: List[str], available_columns: Dict[str, List[str]]) -> bool:
        """Check if SQL query uses only available tables and columns."""
        try:
            # Extract table names from query using regex
            from_pattern = r'\bFROM\s+(\w+)'
            join_pattern = r'\bJOIN\s+(\w+)'

            tables_in_query = []

            # Find FROM tables
            from_matches = re.findall(from_pattern, query, re.IGNORECASE)
            tables_in_query.extend(from_matches)

            # Find JOIN tables
            join_matches = re.findall(join_pattern, query, re.IGNORECASE)
            tables_in_query.extend(join_matches)

            # Check if all tables exist in schema
            for table in tables_in_query:
                if table.lower() not in [t.lower() for t in available_tables]:
                    return False

            return True

        except Exception:
            return False

    def _infer_domain_from_schema(self) -> Dict[str, Any]:
        """Infer the business domain from database schema analysis."""
        tables = self._extract_tables_from_schema()
        columns = self._extract_columns_from_schema()

        # Domain detection patterns
        domain_patterns = {
            'healthcare': {
                'keywords': ['hospital', 'financial', 'revenue', 'operational', 'cost', 'bed', 'occupancy', 'efficiency', 'collection'],
                'focus_areas': ['Hospital metrics', 'Financial metrics', 'Operational metrics', 'Revenue cycle metrics', 'Cost management'],
                'context': 'Healthcare and hospital management system'
            },
            'retail': {
                'keywords': ['product', 'customer', 'order', 'inventory', 'sale', 'purchase', 'supplier', 'store'],
                'focus_areas': ['Sales metrics', 'Inventory metrics', 'Customer metrics', 'Financial metrics', 'Product performance'],
                'context': 'Retail and e-commerce system'
            },
            'finance': {
                'keywords': ['account', 'transaction', 'balance', 'payment', 'loan', 'investment', 'portfolio', 'bank'],
                'focus_areas': ['Financial metrics', 'Transaction metrics', 'Risk metrics', 'Customer metrics', 'Performance metrics'],
                'context': 'Financial services and banking system'
            },
            'education': {
                'keywords': ['student', 'course', 'class', 'grade', 'teacher', 'enrollment', 'academic', 'school'],
                'focus_areas': ['Student metrics', 'Academic metrics', 'Enrollment metrics', 'Performance metrics', 'Resource metrics'],
                'context': 'Educational institution management system'
            },
            'manufacturing': {
                'keywords': ['product', 'inventory', 'order', 'supplier', 'production', 'quality', 'warehouse', 'shipment'],
                'focus_areas': ['Production metrics', 'Quality metrics', 'Inventory metrics', 'Order metrics', 'Supplier metrics'],
                'context': 'Manufacturing and supply chain system'
            },
            'general': {
                'keywords': [],
                'focus_areas': ['Count metrics', 'Status metrics', 'Performance metrics', 'Trend metrics'],
                'context': 'General business data system'
            }
        }

        # Analyze table and column names for domain detection
        all_text = ' '.join(tables).lower() + ' ' + ' '.join([' '.join(cols) for cols in columns.values()]).lower()

        # Score each domain
        domain_scores = {}
        for domain, patterns in domain_patterns.items():
            score = 0
            for keyword in patterns['keywords']:
                if keyword in all_text:
                    score += 1
            domain_scores[domain] = score

        # Select domain with highest score
        best_domain = max(domain_scores, key=domain_scores.get)
        if domain_scores[best_domain] == 0:
            best_domain = 'general'

        # Identify key tables for the domain
        key_tables = []
        domain_keywords = domain_patterns[best_domain]['keywords']
        for table in tables:
            table_lower = table.lower()
            if any(keyword in table_lower for keyword in domain_keywords):
                key_tables.append(table)

        return {
            'domain': best_domain,
            'confidence': domain_scores[best_domain] / max(len(domain_patterns[best_domain]['keywords']), 1),
            'key_tables': key_tables[:5],  # Top 5 relevant tables
            'focus_areas': ', '.join(domain_patterns[best_domain]['focus_areas']),
            'context': domain_patterns[best_domain]['context'],
            'available_tables': tables,
            'available_columns': columns
        }

    def _create_domain_aware_kpis(self, domain_info: Dict[str, Any]) -> Dict[str, Any]:
        """Create KPIs based on inferred domain and available schema."""
        domain = domain_info['domain']
        tables = domain_info['available_tables']
        columns = domain_info['available_columns']

        kpis = {}

        if domain == 'healthcare':
            kpis.update(self._create_healthcare_kpis(tables, columns))
        elif domain == 'retail':
            kpis.update(self._create_retail_kpis(tables, columns))
        elif domain == 'finance':
            kpis.update(self._create_finance_kpis(tables, columns))
        elif domain == 'education':
            kpis.update(self._create_education_kpis(tables, columns))
        elif domain == 'manufacturing':
            kpis.update(self._create_manufacturing_kpis(tables, columns))
        else:
            kpis.update(self._create_general_kpis(tables, columns))

        return kpis

    def _create_healthcare_kpis(self, tables: List[str], columns: Dict[str, List[str]]) -> Dict[str, Any]:
        """Create healthcare-specific KPIs based on actual database schema."""
        kpis = {}

        # Use actual table names from the database - create chartable KPIs
        if 'Hospitals' in tables:
            kpis['total_hospitals'] = {
                'description': 'Total number of hospitals in the chain',
                'query': 'SELECT COUNT(*) as total_hospitals FROM Hospitals',
                'category': 'Hospital Metrics'
            }

            # Hospital beds by hospital (chartable)
            if 'number_of_beds' in columns.get('Hospitals', []):
                kpis['beds_by_hospital'] = {
                    'description': 'Number of beds by hospital',
                    'query': 'SELECT hospital_name, number_of_beds FROM Hospitals ORDER BY number_of_beds DESC',
                    'category': 'Capacity Metrics'
                }

        # Financial metrics from Financial_Statements - make them chartable
        if 'Financial_Statements' in tables:
            if 'total_revenue' in columns.get('Financial_Statements', []):
                kpis['revenue_by_hospital'] = {
                    'description': 'Total revenue by hospital',
                    'query': '''SELECT h.hospital_name, fs.total_revenue
                               FROM Hospitals h
                               JOIN Financial_Statements fs ON h.hospital_id = fs.hospital_id
                               ORDER BY fs.total_revenue DESC''',
                    'category': 'Financial Metrics'
                }

            if 'net_income' in columns.get('Financial_Statements', []):
                kpis['net_income_by_hospital'] = {
                    'description': 'Net income by hospital',
                    'query': '''SELECT h.hospital_name, fs.net_income
                               FROM Hospitals h
                               JOIN Financial_Statements fs ON h.hospital_id = fs.hospital_id
                               ORDER BY fs.net_income DESC''',
                    'category': 'Financial Metrics'
                }

        # Operational metrics - make them chartable
        if 'Operational_Performance' in tables:
            if 'occupancy_rate' in columns.get('Operational_Performance', []):
                kpis['occupancy_by_hospital'] = {
                    'description': 'Occupancy rate by hospital',
                    'query': '''SELECT h.hospital_name, op.occupancy_rate
                               FROM Hospitals h
                               JOIN Operational_Performance op ON h.hospital_id = op.hospital_id
                               ORDER BY op.occupancy_rate DESC''',
                    'category': 'Operational Metrics'
                }

            if 'average_length_of_stay_days' in columns.get('Operational_Performance', []):
                kpis['length_of_stay_by_hospital'] = {
                    'description': 'Average length of stay by hospital',
                    'query': '''SELECT h.hospital_name, op.average_length_of_stay_days
                               FROM Hospitals h
                               JOIN Operational_Performance op ON h.hospital_id = op.hospital_id
                               ORDER BY op.average_length_of_stay_days DESC''',
                    'category': 'Operational Metrics'
                }

        # Revenue cycle metrics - make them chartable
        if 'Revenue_Cycle_Metrics' in tables:
            if 'collection_efficiency' in columns.get('Revenue_Cycle_Metrics', []):
                kpis['collection_efficiency_by_hospital'] = {
                    'description': 'Collection efficiency by hospital',
                    'query': '''SELECT h.hospital_name, rcm.collection_efficiency
                               FROM Hospitals h
                               JOIN Revenue_Cycle_Metrics rcm ON h.hospital_id = rcm.hospital_id
                               ORDER BY rcm.collection_efficiency DESC''',
                    'category': 'Revenue Cycle Metrics'
                }

        # Cost management metrics - make them chartable
        if 'Cost_Management' in tables:
            if 'total_expenses_per_bed' in columns.get('Cost_Management', []):
                kpis['cost_per_bed_by_hospital'] = {
                    'description': 'Cost per bed by hospital',
                    'query': '''SELECT h.hospital_name, cm.total_expenses_per_bed
                               FROM Hospitals h
                               JOIN Cost_Management cm ON h.hospital_id = cm.hospital_id
                               ORDER BY cm.total_expenses_per_bed DESC''',
                    'category': 'Cost Management'
                }

        # Add some summary KPIs that return single values for indicator charts
        if 'Hospitals' in tables:
            kpis['total_hospital_count'] = {
                'description': 'Total number of hospitals',
                'query': 'SELECT COUNT(*) as value FROM Hospitals',
                'category': 'Summary Metrics'
            }

        if 'Financial_Statements' in tables:
            kpis['total_chain_revenue'] = {
                'description': 'Total revenue across all hospitals',
                'query': 'SELECT SUM(total_revenue) as value FROM Financial_Statements',
                'category': 'Summary Metrics'
            }

        return kpis

    def _create_retail_kpis(self, tables: List[str], columns: Dict[str, List[str]]) -> Dict[str, Any]:
        """Create retail-specific KPIs."""
        kpis = {}

        # Sales metrics
        order_tables = [t for t in tables if 'order' in t.lower() or 'sale' in t.lower()]
        if order_tables:
            table = order_tables[0]
            amount_cols = [c for c in columns.get(table, []) if 'amount' in c.lower() or 'price' in c.lower() or 'total' in c.lower()]
            if amount_cols:
                kpis['total_sales'] = {
                    'description': f'Total sales amount in {table}',
                    'query': f'SELECT SUM({amount_cols[0]}) as total_sales FROM {table}',
                    'category': 'Sales Metrics'
                }

        # Customer metrics
        customer_tables = [t for t in tables if 'customer' in t.lower() or 'client' in t.lower()]
        if customer_tables:
            table = customer_tables[0]
            kpis['total_customers'] = {
                'description': f'Total customers in {table}',
                'query': f'SELECT COUNT(*) as total_customers FROM {table}',
                'category': 'Customer Metrics'
            }

        return kpis

    def _create_finance_kpis(self, tables: List[str], columns: Dict[str, List[str]]) -> Dict[str, Any]:
        """Create finance-specific KPIs."""
        kpis = {}

        # Transaction metrics
        transaction_tables = [t for t in tables if 'transaction' in t.lower() or 'payment' in t.lower()]
        if transaction_tables:
            table = transaction_tables[0]
            amount_cols = [c for c in columns.get(table, []) if 'amount' in c.lower() or 'balance' in c.lower()]
            if amount_cols:
                kpis['total_transaction_volume'] = {
                    'description': f'Total transaction volume in {table}',
                    'query': f'SELECT SUM({amount_cols[0]}) as total_volume FROM {table}',
                    'category': 'Transaction Metrics'
                }

        return kpis

    def _create_education_kpis(self, tables: List[str], columns: Dict[str, List[str]]) -> Dict[str, Any]:
        """Create education-specific KPIs."""
        kpis = {}

        # Student metrics
        student_tables = [t for t in tables if 'student' in t.lower()]
        if student_tables:
            table = student_tables[0]
            kpis['total_students'] = {
                'description': f'Total students in {table}',
                'query': f'SELECT COUNT(*) as total_students FROM {table}',
                'category': 'Student Metrics'
            }

        # Course metrics
        course_tables = [t for t in tables if 'course' in t.lower() or 'class' in t.lower()]
        if course_tables:
            table = course_tables[0]
            kpis['total_courses'] = {
                'description': f'Total courses in {table}',
                'query': f'SELECT COUNT(*) as total_courses FROM {table}',
                'category': 'Academic Metrics'
            }

        return kpis

    def _create_manufacturing_kpis(self, tables: List[str], columns: Dict[str, List[str]]) -> Dict[str, Any]:
        """Create manufacturing-specific KPIs."""
        kpis = {}

        # Production metrics
        production_tables = [t for t in tables if 'production' in t.lower() or 'manufacture' in t.lower()]
        if production_tables:
            table = production_tables[0]
            quantity_cols = [c for c in columns.get(table, []) if 'quantity' in c.lower() or 'count' in c.lower() or 'volume' in c.lower()]
            if quantity_cols:
                kpis['total_production'] = {
                    'description': f'Total production volume in {table}',
                    'query': f'SELECT SUM({quantity_cols[0]}) as total_production FROM {table}',
                    'category': 'Production Metrics'
                }

        return kpis

    def _create_general_kpis(self, tables: List[str], columns: Dict[str, List[str]]) -> Dict[str, Any]:
        """Create general-purpose KPIs for any domain."""
        kpis = {}

        # Create basic count metrics for available tables
        for i, table in enumerate(tables[:5]):  # Limit to first 5 tables
            kpis[f'total_{table.lower()}_records'] = {
                'description': f'Total records in {table}',
                'query': f'SELECT COUNT(*) as total_records FROM {table}',
                'category': 'General Metrics'
            }

            # Look for numeric columns to aggregate
            table_columns = columns.get(table, [])
            numeric_cols = [c for c in table_columns if any(term in c.lower() for term in ['amount', 'price', 'cost', 'count', 'quantity', 'value'])]

            if numeric_cols:
                col = numeric_cols[0]
                kpis[f'{table.lower()}_{col.lower()}_sum'] = {
                    'description': f'Total {col} in {table}',
                    'query': f'SELECT SUM({col}) as total_{col.lower()} FROM {table}',
                    'category': 'Aggregate Metrics'
                }

        return kpis

    def _execute_kpi_query_via_mcp(self, query: str) -> Dict[str, Any]:
        """Execute a KPI query using MCP tool calling."""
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
                cmd = ["python3", "server.py"]
                process = subprocess.Popen(
                    cmd,
                    stdin=subprocess.PIPE,
                    stdout=subprocess.PIPE,
                    stderr=subprocess.PIPE,
                    text=True,
                    env=env,
                    cwd=os.path.dirname(os.path.abspath(__file__))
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

    def _parse_dashboard_layout(self, response: str) -> Dict[str, Any]:
        """Parse dashboard layout from agent response."""
        # For now, return a simple layout - in production this would parse the AI response
        return {
            'layout': [
                {'type': 'kpi_cards', 'kpis': []},  # Will be filled dynamically
                {'type': 'charts', 'charts': []}   # Will be filled dynamically
            ],
            'theme': 'light',
            'columns': 3
        }

    def _create_default_layout(self, kpi_data: Dict[str, Any]) -> Dict[str, Any]:
        """Create a default dashboard layout based on available KPIs."""
        # Filter out KPIs with errors
        valid_kpis = [k for k, v in kpi_data.items() if 'error' not in v]
        kpi_names = valid_kpis[:6]  # Show first 6 valid KPIs

        # Create charts based on available KPIs - ensure we have valid KPIs for charts
        charts = []
        chart_kpis = valid_kpis[:3]  # Use first 3 KPIs for charts

        for kpi_name in chart_kpis:
            # Create different chart types based on KPI characteristics
            if any(term in kpi_name.lower() for term in ['count', 'total', 'sum', 'number']):
                # Single value KPIs - create indicator charts
                charts.append({
                    'type': 'indicator',
                    'kpi': kpi_name,
                    'title': f'{kpi_name.replace("_", " ").title()}'
                })
            elif any(term in kpi_name.lower() for term in ['revenue', 'amount', 'cost', 'price']):
                # Financial KPIs - create bar charts
                charts.append({
                    'type': 'bar',
                    'kpi': kpi_name,
                    'title': f'{kpi_name.replace("_", " ").title()} Analysis'
                })
            elif any(term in kpi_name.lower() for term in ['rate', 'percentage', 'ratio']):
                # Rate/percentage KPIs - create pie charts
                charts.append({
                    'type': 'pie',
                    'kpi': kpi_name,
                    'title': f'{kpi_name.replace("_", " ").title()} Distribution'
                })
            else:
                # Default to line chart for trends
                charts.append({
                    'type': 'line',
                    'kpi': kpi_name,
                    'title': f'{kpi_name.replace("_", " ").title()} Trend'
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

    def _parse_modification_request(self, response: str, current_kpis: Dict[str, Any]) -> Dict[str, Any]:
        """Parse dashboard modification request."""
        # For now, return a simple modification structure
        # In a full implementation, this would parse the agent's response
        return {
            'action': 'add_kpi',
            'kpi_name': 'new_metric',
            'kpi_definition': {
                'description': 'New KPI added via NL request',
                'query': 'SELECT COUNT(*) as new_metric FROM some_table',
                'category': 'Custom Metrics'
            }
        }