#!/usr/bin/env python3

import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from typing import Dict, Any, List
import json

class DashboardRenderer:
    def __init__(self):
        self.color_scheme = {
            'primary': '#1f77b4',
            'secondary': '#ff7f0e',
            'success': '#2ca02c',
            'danger': '#d62728',
            'warning': '#ff9896',
            'info': '#aec7e8'
        }

    def render_dashboard(self, kpi_data: Dict[str, Any], layout_config: Dict[str, Any]):
        """Render the complete dashboard based on KPI data and layout configuration."""

        # Set up the layout
        columns = layout_config.get('columns', 3)

        # Render KPI cards first
        self._render_kpi_cards(kpi_data, columns)

        # Render charts
        self._render_charts(kpi_data, layout_config)

        # Render data tables
        self._render_data_tables(kpi_data)

    def _render_kpi_cards(self, kpi_data: Dict[str, Any], columns: int):
        """Render KPI cards in a grid layout."""
        st.subheader("📊 Key Performance Indicators")

        # Filter out KPIs with errors
        valid_kpis = {k: v for k, v in kpi_data.items() if 'error' not in v}

        if not valid_kpis:
            st.warning("No valid KPIs to display")
            return

        # Create columns for KPI cards
        cols = st.columns(min(columns, len(valid_kpis)))

        for i, (kpi_name, kpi_info) in enumerate(valid_kpis.items()):
            with cols[i % columns]:
                self._render_kpi_card(kpi_name, kpi_info)

    def _render_kpi_card(self, kpi_name: str, kpi_info: Dict[str, Any]):
        """Render a single KPI card."""
        with st.container():
            # Card styling
            st.markdown("""
            <style>
            .kpi-card {
                background-color: #f8f9fa;
                padding: 20px;
                border-radius: 10px;
                border-left: 5px solid #1f77b4;
                margin: 10px 0;
                box-shadow: 0 2px 4px rgba(0,0,0,0.1);
            }
            .kpi-title {
                font-size: 14px;
                color: #6c757d;
                margin-bottom: 5px;
                text-transform: uppercase;
                font-weight: 600;
            }
            .kpi-value {
                font-size: 28px;
                font-weight: bold;
                color: #1f77b4;
                margin: 0;
            }
            .kpi-description {
                font-size: 12px;
                color: #6c757d;
                margin-top: 5px;
            }
            </style>
            """, unsafe_allow_html=True)

            # Handle different KPI info formats
            if not isinstance(kpi_info, dict):
                # If kpi_info is not a dict, show basic info
                formatted_value = "N/A"
                description = f"KPI: {kpi_name}"
            else:
                # Get the value - try multiple possible formats
                value_data = None
                if 'result' in kpi_info and isinstance(kpi_info['result'], dict):
                    result = kpi_info['result']
                    if 'rows' in result and result['rows']:
                        # Use the first row's first value
                        first_row = result['rows'][0]
                        if first_row:
                            first_key = list(first_row.keys())[0]
                            value_data = first_row[first_key]
                elif 'value' in kpi_info:
                    value_data = kpi_info['value']

                # Format the value
                if value_data is not None:
                    if isinstance(value_data, (int, float)):
                        if value_data >= 1000000:
                            formatted_value = f"{value_data/1000000:.1f}M"
                        elif value_data >= 1000:
                            formatted_value = f"{value_data/1000:.1f}K"
                        else:
                            formatted_value = f"{value_data:,.0f}"
                    else:
                        formatted_value = str(value_data)
                else:
                    formatted_value = "N/A"

                description = kpi_info.get('description', f'KPI: {kpi_name}')

            # Render the card
            st.markdown(f"""
            <div class="kpi-card">
                <div class="kpi-title">{kpi_name.replace('_', ' ').title()}</div>
                <div class="kpi-value">{formatted_value}</div>
                <div class="kpi-description">{description}</div>
            </div>
            """, unsafe_allow_html=True)

            # Show raw data on click
            with st.expander("View Details"):
                st.json(kpi_info)

    def _render_charts(self, kpi_data: Dict[str, Any], layout_config: Dict[str, Any]):
        """Render charts based on layout configuration."""
        # Filter out KPIs with errors for chart creation
        valid_kpis = {k: v for k, v in kpi_data.items() if 'error' not in kpi_data[k]}

        if not valid_kpis:
            st.info("ℹ️ No valid KPIs available for chart generation")
            return

        # Create charts for valid KPIs
        st.subheader("📈 Analytics Charts")

        # Group KPIs by category for better organization
        categories = {}
        for kpi_name, kpi_info in valid_kpis.items():
            # Handle different kpi_info formats
            if isinstance(kpi_info, dict):
                category = kpi_info.get('category', 'General')
            else:
                category = 'General'
            if category not in categories:
                categories[category] = []
            categories[category].append((kpi_name, kpi_info))

        # Create charts for each category
        for category, kpis in categories.items():
            with st.expander(f"📊 {category} Charts", expanded=True):
                cols = st.columns(min(2, len(kpis)))

                for i, (kpi_name, kpi_info) in enumerate(kpis[:4]):  # Limit to 4 charts per category
                    with cols[i % 2]:
                        self._render_single_chart_from_kpi(kpi_name, kpi_info)

    def _render_single_chart(self, chart_config: Dict[str, Any], kpi_data: Dict[str, Any]):
        """Render a single chart."""
        chart_type = chart_config.get('type', 'bar')
        kpi_name = chart_config.get('kpi', '')
        title = chart_config.get('title', f'{kpi_name} Chart')

        if kpi_name not in kpi_data:
            st.warning(f"⚠️ KPI '{kpi_name}' not found for chart")
            return

        kpi_info = kpi_data[kpi_name]

        # Check for errors in KPI data
        if 'error' in kpi_info:
            st.warning(f"⚠️ Cannot create chart for KPI '{kpi_name}': {kpi_info['error']}")
            return

        value_data = kpi_info.get('value', {})

        if not value_data:
            st.info(f"ℹ️ No chartable data available for KPI '{kpi_name}'")
            return

        # Handle single value KPIs (like counts, totals)
        if isinstance(value_data, dict) and len(value_data) == 1:
            # Single value - create a simple indicator chart
            key = list(value_data.keys())[0]
            value = value_data[key]

            if isinstance(value, (int, float)):
                fig = go.Figure(data=[
                    go.Indicator(
                        mode="number",
                        value=value,
                        title={"text": title},
                        number={"font": {"size": 50}}
                    )
                ])
                st.plotly_chart(fig, use_container_width=True)
                return

        # Handle different chart types
        try:
            if chart_type == 'indicator':
                # Single value indicator chart
                if isinstance(value_data, dict) and value_data:
                    key = list(value_data.keys())[0]
                    value = value_data[key]

                    if isinstance(value, (int, float)):
                        fig = go.Figure(data=[
                            go.Indicator(
                                mode="number",
                                value=value,
                                title={"text": title},
                                number={"font": {"size": 50}}
                            )
                        ])
                        st.plotly_chart(fig, use_container_width=True)
                    else:
                        st.info(f"ℹ️ Indicator chart requires numeric value for KPI '{kpi_name}'")
                else:
                    st.info(f"ℹ️ No data available for indicator chart '{kpi_name}'")

            elif chart_type == 'bar':
                if isinstance(value_data, dict) and len(value_data) > 1:
                    fig = go.Figure(data=[
                        go.Bar(
                            x=list(value_data.keys()),
                            y=list(value_data.values()),
                            marker_color=self.color_scheme['primary']
                        )
                    ])
                    fig.update_layout(
                        title=title,
                        xaxis_title="Categories",
                        yaxis_title="Values"
                    )
                    st.plotly_chart(fig, use_container_width=True)
                else:
                    st.info(f"ℹ️ Bar chart requires multiple data points for KPI '{kpi_name}'")

            elif chart_type == 'line':
                if isinstance(value_data, dict) and len(value_data) > 1:
                    fig = go.Figure(data=[
                        go.Scatter(
                            x=list(value_data.keys()),
                            y=list(value_data.values()),
                            mode='lines+markers',
                            line=dict(color=self.color_scheme['secondary'])
                        )
                    ])
                    fig.update_layout(
                        title=title,
                        xaxis_title="Time Period",
                        yaxis_title="Values"
                    )
                    st.plotly_chart(fig, use_container_width=True)
                else:
                    st.info(f"ℹ️ Line chart requires multiple data points for KPI '{kpi_name}'")

            elif chart_type == 'pie':
                if isinstance(value_data, dict) and len(value_data) > 1:
                    fig = go.Figure(data=[
                        go.Pie(
                            labels=list(value_data.keys()),
                            values=list(value_data.values()),
                            marker_colors=list(self.color_scheme.values())[:len(value_data)]
                        )
                    ])
                    fig.update_layout(title=title)
                    st.plotly_chart(fig, use_container_width=True)
                else:
                    st.info(f"ℹ️ Pie chart requires multiple data points for KPI '{kpi_name}'")

        except Exception as e:
            st.warning(f"⚠️ Failed to create chart for KPI '{kpi_name}': {e}")

    def _render_single_chart_from_kpi(self, kpi_name: str, kpi_info: Dict[str, Any]):
        """Render a single chart directly from KPI data."""
        try:
            # Get the raw result data
            result = kpi_info.get('result', {})
            rows = result.get('rows', [])

            if not rows:
                st.info(f"ℹ️ No data available for KPI '{kpi_name}'")
                return

            # Handle different data formats
            if len(rows) == 1 and len(rows[0]) == 1:
                # Single value - create indicator chart
                value = list(rows[0].values())[0]
                if isinstance(value, (int, float)):
                    fig = go.Figure(data=[
                        go.Indicator(
                            mode="number",
                            value=value,
                            title={"text": kpi_name.replace("_", " ").title()},
                            number={"font": {"size": 40}}
                        )
                    ])
                    st.plotly_chart(fig, use_container_width=True)
                else:
                    st.metric(
                        label=kpi_name.replace("_", " ").title(),
                        value=str(value)
                    )
            elif len(rows) > 1 and len(rows[0]) == 2:
                # Two-column data (name, value) - create bar chart
                labels = [row[list(row.keys())[0]] for row in rows]
                values = [row[list(row.keys())[1]] for row in rows]

                # Truncate long labels
                labels = [str(label)[:20] + "..." if len(str(label)) > 20 else str(label) for label in labels]

                fig = go.Figure(data=[
                    go.Bar(
                        x=labels,
                        y=values,
                        marker_color='lightblue'
                    )
                ])

                fig.update_layout(
                    title=kpi_name.replace("_", " ").title(),
                    xaxis_title="Hospital",
                    yaxis_title="Value",
                    showlegend=False
                )

                st.plotly_chart(fig, use_container_width=True)
            else:
                # Multi-column or complex data - show as table
                df = pd.DataFrame(rows)
                st.subheader(f"📊 {kpi_name.replace('_', ' ').title()}")
                st.dataframe(df, use_container_width=True)

        except Exception as e:
            st.warning(f"⚠️ Failed to create chart for KPI '{kpi_name}': {e}")
            # Fallback: show raw data
            try:
                result = kpi_info.get('result', {})
                rows = result.get('rows', [])
                if rows:
                    df = pd.DataFrame(rows)
                    st.dataframe(df, use_container_width=True)
            except:
                st.error(f"Could not display data for {kpi_name}")

    def _render_data_tables(self, kpi_data: Dict[str, Any]):
        """Render data tables for detailed KPI analysis."""
        st.subheader("📋 Detailed KPI Data")

        # Create tabs for different categories
        categories = {}
        for kpi_name, kpi_info in kpi_data.items():
            # Handle different kpi_info formats
            if isinstance(kpi_info, dict):
                category = kpi_info.get('category', 'General')
            else:
                category = 'General'

            if category not in categories:
                categories[category] = []
            categories[category].append((kpi_name, kpi_info))

        if categories:
            tabs = st.tabs(list(categories.keys()))

            for tab, (category, kpis) in zip(tabs, categories.items()):
                with tab:
                    for kpi_name, kpi_info in kpis:
                        with st.expander(f"📊 {kpi_name.replace('_', ' ').title()}"):
                            if isinstance(kpi_info, dict):
                                if 'error' in kpi_info:
                                    st.error(f"Error: {kpi_info['error']}")
                                else:
                                    # Try to get data from result
                                    result = kpi_info.get('result', {})
                                    if result and 'rows' in result:
                                        rows = result['rows']
                                        if rows:
                                            df = pd.DataFrame(rows)
                                            st.dataframe(df, use_container_width=True)

                                    # Show the SQL query
                                    if 'query' in kpi_info:
                                        st.code(kpi_info['query'], language='sql')

                                    # Show description
                                    if 'description' in kpi_info:
                                        st.info(kpi_info['description'])
                            else:
                                # Handle non-dict kpi_info
                                st.write(f"KPI: {kpi_name}")
                                st.write(f"Data: {kpi_info}")

    def render_dashboard_modification_interface(self):
        """Render interface for modifying dashboard via natural language."""
        st.subheader("🎨 Modify Dashboard")

        modification_request = st.text_area(
            "Describe how you want to modify the dashboard:",
            placeholder="e.g., Add a chart showing revenue by department, Remove the bed occupancy KPI, Add a new metric for patient satisfaction",
            height=100
        )

        if st.button("🔄 Apply Modifications", type="secondary"):
            if modification_request.strip():
                with st.spinner("🤖 AI is analyzing your modification request..."):
                    # This would call the EDA agent to process the modification
                    st.success("Dashboard modification request submitted!")
                    st.info("In a full implementation, this would modify the dashboard based on your natural language request.")
            else:
                st.warning("Please enter a modification request")

    def export_dashboard_config(self, kpi_data: Dict[str, Any], layout_config: Dict[str, Any]):
        """Export dashboard configuration as JSON."""
        config = {
            'kpis': kpi_data,
            'layout': layout_config,
            'timestamp': pd.Timestamp.now().isoformat()
        }

        st.download_button(
            label="📥 Export Dashboard Config",
            data=json.dumps(config, indent=2),
            file_name="dashboard_config.json",
            mime="application/json"
        )