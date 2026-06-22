import streamlit as st
import pandas as pd
import os
from dotenv import load_dotenv
import plotly.express as px
import plotly.graph_objects as go

# Import our custom modules
from data_processor import load_data, standardize_columns, calculate_kpis, get_aggregations
from database import get_db_connection, load_to_sqlite, get_db_schema
from ai_agent import generate_strategic_report, run_agentic_data_chat

# Load environment variables (from .env file if it exists)
load_dotenv()

# App Configuration
st.set_page_config(
    page_title="AI Business Insights Assistant",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom Styling for card-like metric presentation
st.markdown("""
    <style>
    .metric-card {
        background-color: #f8f9fa;
        padding: 20px;
        border-radius: 10px;
        border: 1px solid #e9ecef;
        box-shadow: 0 4px 6px rgba(0, 0, 0, 0.05);
        text-align: center;
    }
    .metric-title {
        font-size: 0.9rem;
        color: #6c757d;
        font-weight: 500;
        margin-bottom: 5px;
    }
    .metric-value {
        font-size: 1.8rem;
        color: #1e3a8a;
        font-weight: 700;
    }
    /* Dark mode adjustments */
    @media (prefers-color-scheme: dark) {
        .metric-card {
            background-color: #1e293b !important;
            border-color: #334155 !important;
        }
        .metric-title {
            color: #94a3b8 !important;
        }
        .metric-value {
            color: #38bdf8 !important;
        }
    }
    </style>
""", unsafe_allow_html=True)

# -------------------------------------------------------------------
# SESSION STATE INITIALIZATION
# -------------------------------------------------------------------
if 'db_conn' not in st.session_state:
    st.session_state.db_conn = get_db_connection()

if 'chat_history' not in st.session_state:
    st.session_state.chat_history = []

if 'strategic_report' not in st.session_state:
    st.session_state.strategic_report = None

if 'current_file_name' not in st.session_state:
    st.session_state.current_file_name = None

# Helper to check if API key is active
def get_api_key():
    # Priority 1: Sidebar User Input
    if 'openai_api_key_input' in st.session_state and st.session_state.openai_api_key_input:
        return st.session_state.openai_api_key_input
    # Priority 2: System Environment Variable
    env_key = os.getenv("OPENAI_API_KEY")
    if env_key:
        return env_key
    return None

# -------------------------------------------------------------------
# SIDEBAR
# -------------------------------------------------------------------
with st.sidebar:
    st.title("⚙️ Control Panel")
    st.write("Configure settings, upload data, and initialize the AI Engine.")
    st.markdown("---")

    # 1. API Key Section
    st.subheader("🔑 OpenAI Credentials")
    env_key_exists = os.getenv("OPENAI_API_KEY") is not None

    if env_key_exists:
        st.success("API Key detected in environment variables!")
        api_key_to_use = os.getenv("OPENAI_API_KEY")
    else:
        api_key_input = st.text_input(
            "OpenAI API Key:",
            type="password",
            placeholder="sk-...",
            help="Your key remains secure and is never stored on any server.",
            key="openai_api_key_input"
        )
        api_key_to_use = get_api_key()
        if not api_key_to_use:
            st.warning("Please enter your OpenAI API key to unlock the AI Strategic Report and Chat features.")

    # 2. Model Settings
    selected_model = st.selectbox(
        "🧠 AI Model",
        options=["gpt-4o-mini", "gpt-4o"],
        index=0,
        help="gpt-4o-mini is ultra-fast and highly cost-effective. gpt-4o offers advanced analysis capabilities."
    )

    st.markdown("---")

    # 3. File Uploader
    st.subheader("📁 Upload Sales Data")
    uploaded_file = st.file_uploader(
        "Upload CSV or Excel sheet:",
        type=["csv", "xlsx", "xls"],
        help="Upload sales transcripts containing at minimum date, sales, and categories."
    )

    st.markdown("---")
    st.info(
        "**💡 Pro-Tip:** No data? No problem! If you don't upload a file, the app automatically loads a realistic pre-configured dataset so you can explore all features immediately!"
    )

# -------------------------------------------------------------------
# LOAD AND STANDARDIZE DATA
# -------------------------------------------------------------------
# Use custom dataset as default if nothing is uploaded
if uploaded_file is not None:
    try:
        raw_df = load_data(uploaded_file)
        # Clear database and state on new file upload to avoid crossover data
        if st.session_state.current_file_name != uploaded_file.name:
            st.session_state.chat_history = []
            st.session_state.strategic_report = None
            st.session_state.current_file_name = uploaded_file.name
    except Exception as e:
        st.error(f"Failed to load file: {str(e)}")
        st.stop()
else:
    # Load fallback CSV
    sample_path = "sample_sales.csv"
    if os.path.exists(sample_path):
        raw_df = pd.read_csv(sample_path)
        st.session_state.current_file_name = "sample_sales.csv"
    else:
        st.error("Error: Sample sales CSV not found and no file was uploaded.")
        st.stop()

# Run the data standardizing engine
df, mapping_report = standardize_columns(raw_df)

# Sync cleaned DataFrame to the in-memory SQL database
load_to_sqlite(df, st.session_state.db_conn, "sales")
schema_desc = get_db_schema(st.session_state.db_conn, "sales")

# Precompute primary aggregations and KPIs
kpis = calculate_kpis(df)
aggregations = get_aggregations(df)

# -------------------------------------------------------------------
# MAIN WINDOW HEADER
# -------------------------------------------------------------------
st.title("🤖 AI Business Insights Assistant")
st.write(
    f"Transforming raw transaction records into strategic board-ready reports. *Currently analyzing:* `{st.session_state.current_file_name}`"
)

# Render warning about missing API key at the top of the main area if not set
if not api_key_to_use:
    st.warning("⚠️ **AI Features are locked.** Enter an OpenAI API key in the sidebar panel to unlock AI-powered recommendations and natural language database chatting.")

# -------------------------------------------------------------------
# MULTI-TAB NAVIGATION
# -------------------------------------------------------------------
tab_dashboard, tab_report, tab_chat, tab_sql, tab_raw = st.tabs([
    "📊 Executive Dashboard", 
    "🤖 Strategic Report & SWOT", 
    "💬 Chat with Your Data", 
    "🔍 SQL Query Lab",
    "📋 Raw Data View"
])

# ===================================================================
# TAB 1: EXECUTIVE DASHBOARD
# ===================================================================
with tab_dashboard:
    st.subheader("📈 Quick Core Performance Indicators")

    # Render KPI Cards in columns
    kpi_cols = st.columns(5)

    with kpi_cols[0]:
        st.markdown(
            f'<div class="metric-card">'
            f'<div class="metric-title">TOTAL REVENUE</div>'
            f'<div class="metric-value">${kpis["Total Revenue"]:,.2f}</div>'
            f'</div>', 
            unsafe_allow_html=True
        )

    with kpi_cols[1]:
        margin_color = "#10b981" if kpis["Total Profit"] >= 0 else "#ef4444"
        st.markdown(
            f'<div class="metric-card">'
            f'<div class="metric-title">TOTAL PROFIT</div>'
            f'<div class="metric-value" style="color: {margin_color};">${kpis["Total Profit"]:,.2f}</div>'
            f'</div>', 
            unsafe_allow_html=True
        )

    with kpi_cols[2]:
        st.markdown(
            f'<div class="metric-card">'
            f'<div class="metric-title">PROFIT MARGIN</div>'
            f'<div class="metric-value">{kpis["Profit Margin"]:.2f}%</div>'
            f'</div>', 
            unsafe_allow_html=True
        )

    with kpi_cols[3]:
        st.markdown(
            f'<div class="metric-card">'
            f'<div class="metric-title">TOTAL ORDERS</div>'
            f'<div class="metric-value">{kpis["Total Orders"]:,}</div>'
            f'</div>', 
            unsafe_allow_html=True
        )

    with kpi_cols[4]:
        st.markdown(
            f'<div class="metric-card">'
            f'<div class="metric-title">AVERAGE ORDER VALUE</div>'
            f'<div class="metric-value">${kpis["Average Order Value"]:,.2f}</div>'
            f'</div>', 
            unsafe_allow_html=True
        )

    st.write("")
    st.markdown("---")
    st.subheader("📊 Interactive Visual Trend Analytics")

    # Plotly Grid Visuals
    plot_row_1_left, plot_row_1_right = st.columns(2)

    with plot_row_1_left:
        st.markdown("**Monthly Sales & Profit Growth Trend**")
        trend_df = aggregations["monthly_trend"]
        fig_trend = go.Figure()
        fig_trend.add_trace(go.Scatter(
            x=trend_df['YearMonth'], y=trend_df['Sales'],
            mode='lines+markers', name='Sales ($)',
            line=dict(color='#1e3a8a', width=3)
        ))
        fig_trend.add_trace(go.Bar(
            x=trend_df['YearMonth'], y=trend_df['Profit'],
            name='Profit ($)', marker_color='#10b981',
            opacity=0.75
        ))
        fig_trend.update_layout(
            margin=dict(l=20, r=20, t=10, b=20),
            height=350, legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1)
        )
        st.plotly_chart(fig_trend, use_container_width=True)

    with plot_row_1_right:
        st.markdown("**Sales Contribution by Category**")
        cat_df = aggregations["category_summary"]
        fig_cat = px.pie(
            cat_df, names='Category', values='Sales',
            hole=0.4, color_discrete_sequence=px.colors.qualitative.Prism
        )
        fig_cat.update_layout(margin=dict(l=20, r=20, t=10, b=20), height=350)
        st.plotly_chart(fig_cat, use_container_width=True)

    plot_row_2_left, plot_row_2_right = st.columns(2)

    with plot_row_2_left:
        st.markdown("**Regional Revenue & Profit Breakdown**")
        reg_df = aggregations["region_summary"]
        fig_reg = px.bar(
            reg_df, x='Region', y=['Sales', 'Profit'],
            barmode='group', color_discrete_map={'Sales': '#1e3a8a', 'Profit': '#10b981'}
        )
        fig_reg.update_layout(margin=dict(l=20, r=20, t=10, b=20), height=350)
        st.plotly_chart(fig_reg, use_container_width=True)

    with plot_row_2_right:
        st.markdown("**Top 10 Products by Total Sales**")
        prod_df = aggregations["top_products"].sort_values(by='Sales', ascending=True)
        fig_prod = px.bar(
            prod_df, y='Product', x='Sales',
            orientation='h', color='Profit',
            color_continuous_scale='Viridis',
            labels={'Sales': 'Sales ($)'}
        )
        fig_prod.update_layout(margin=dict(l=20, r=20, t=10, b=20), height=350)
        st.plotly_chart(fig_prod, use_container_width=True)

# ===================================================================
# TAB 2: AI STRATEGIC REPORT & SWOT
# ===================================================================
with tab_report:
    st.subheader("🤖 Strategic Business Performance Report")
    st.write(
        "Let the AI analyze overall categories, regional disparities, and monthly metrics to draft a professional strategic recommendation plan and SWOT analysis."
    )

    if not api_key_to_use:
        st.info("💡 Please configure your OpenAI API Key in the left sidebar to activate this reporting module.")
    else:
        # Check if a report was already generated
        if st.session_state.strategic_report:
            st.success("Analysis report is fully loaded!")
            st.markdown(st.session_state.strategic_report)

            # Download Button
            st.download_button(
                label="📥 Download Full Report as Text File",
                data=st.session_state.strategic_report,
                file_name=f"AI_Strategic_Report_{st.session_state.current_file_name.split('.')[0]}.md",
                mime="text/markdown"
            )

            st.markdown("---")
            if st.button("🔄 Regenerate Report with New Parameters"):
                st.session_state.strategic_report = None
                st.rerun()
        else:
            if st.button("🚀 Generate Strategic Business Report"):
                with st.spinner("Analyzing tables, identifying trends, and drafting executive report... Please hold on."):
                    report = generate_strategic_report(api_key_to_use, kpis, aggregations, model=selected_model)
                    st.session_state.strategic_report = report
                st.rerun()

# ===================================================================
# TAB 3: CONVERSATIONAL BI (CHAT WITH YOUR DATA)
# ===================================================================
with tab_chat:
    st.subheader("💬 Chat-Driven Business Intelligence")
    st.write(
        "Ask questions about your data in natural language (e.g., *'What is our total profit margin in the Central region?'* or *'Show me top 5 customers by sales'*) and the system will automatically write SQL, extract data, and explain it."
    )

    # Display the column mappings and SQLite table info
    with st.expander("🔍 View Database Schema and Columns"):
        st.markdown(f"The uploaded file is structured as table `sales`. Available columns:")
        st.code(schema_desc, language="text")

    st.write("")

    # Suggested Prompts Row
    st.markdown("**💡 Try these suggested questions:**")
    suggested_cols = st.columns(4)
    suggest_1 = "Show me the total revenue and profit of each product category."
    suggest_2 = "What are the top 3 best-performing regions based on profit margin?"
    suggest_3 = "Compare sales volume of Office Supplies vs Technology."
    suggest_4 = "Identify the customer who bought the highest quantity of products."

    clicked_prompt = None
    with suggested_cols[0]:
        if st.button("📊 Category Financials", help=suggest_1, use_container_width=True):
            clicked_prompt = suggest_1
    with suggested_cols[1]:
        if st.button("🌎 Region Rank", help=suggest_2, use_container_width=True):
            clicked_prompt = suggest_2
    with suggested_cols[2]:
        if st.button("📦 Technology vs Office", help=suggest_3, use_container_width=True):
            clicked_prompt = suggest_3
    with suggested_cols[3]:
        if st.button("👤 Top Purchaser", help=suggest_4, use_container_width=True):
            clicked_prompt = suggest_4

    st.markdown("---")

    # Display Chat History
    for message in st.session_state.chat_history:
        with st.chat_message(message["role"]):
            st.markdown(message["content"])
            if "sql" in message:
                with st.expander("🔍 SQL Query and Query Results"):
                    st.code(message["sql"], language="sql")
                    if "dataframe" in message:
                        st.dataframe(pd.DataFrame(message["dataframe"]))

    # Handle user interaction
    user_input = st.chat_input("Ask a question about your sales data...")
    if clicked_prompt:
        user_input = clicked_prompt

    if user_input:
        if not api_key_to_use:
            st.error("Please enter an OpenAI API key in the sidebar panel to use the Data Chat feature.")
        else:
            # 1. Add user prompt to chat history
            st.session_state.chat_history.append({"role": "user", "content": user_input})
            with st.chat_message("user"):
                st.markdown(user_input)

            # 2. Query AI Agent
            with st.chat_message("assistant"):
                with st.spinner("AI is thinking, writing SQL, and analyzing findings..."):
                    result = run_agentic_data_chat(
                        api_key=api_key_to_use,
                        user_question=user_input,
                        schema_str=schema_desc,
                        conn=st.session_state.db_conn,
                        conversation_history=st.session_state.chat_history[:-1],
                        model=selected_model
                    )

                # 3. Present Results
                if result["success"]:
                    st.markdown(result["answer"])
                    with st.expander("🔍 SQL Query and Query Results"):
                        st.code(result["sql"], language="sql")
                        st.dataframe(result["data"])

                    # Log message with metadata inside state
                    st.session_state.chat_history.append({
                        "role": "assistant",
                        "content": result["answer"],
                        "sql": result["sql"],
                        "dataframe": result["data"].to_dict(orient="list")
                    })
                else:
                    st.markdown(result["answer"])
                    st.session_state.chat_history.append({
                        "role": "assistant",
                        "content": result["answer"]
                    })
            st.rerun()

# ===================================================================
# TAB 4: SQL QUERY LAB
# ===================================================================
with tab_sql:
    st.subheader("🔍 SQL Query Playground")
    st.write(
        "Write raw SQLite compliant SQL SELECT statements directly against the `sales` table. Excellent for technical analysts who want granular control."
    )

    # Pre-populate with a simple SELECT query template
    query_template = "SELECT Category, Region, SUM(Sales) as Total_Sales, SUM(Profit) as Total_Profit \nFROM sales \nGROUP BY Category, Region \nORDER BY Total_Sales DESC;"
    sql_text = st.text_area("Write SQL SELECT Query:", value=query_template, height=150)

    if st.button("⚡ Execute SQL Query"):
        try:
            from database import execute_sql_query
            query_results = execute_sql_query(sql_text, st.session_state.db_conn)
            st.success(f"Execution Successful! {len(query_results)} rows returned.")
            st.dataframe(query_results)

            # Download results as CSV
            csv_data = query_results.to_csv(index=False).encode('utf-8')
            st.download_button(
                label="📥 Export Query Results to CSV",
                data=csv_data,
                file_name="sql_query_output.csv",
                mime="text/csv"
            )
        except Exception as e:
            st.error(f"SQL Execution Error: {str(e)}")

# ===================================================================
# TAB 5: RAW DATA VIEW
# ===================================================================
with tab_raw:
    st.subheader("📋 Parsed Cleaned Dataset")
    st.write(
        "Review how the app has loaded, processed, and aligned your uploaded columns. These columns are active in the SQL engine."
    )

    # Display Column Translation Map
    st.markdown("**🧬 Auto-detected Column Aliases mapping:**")
    mapping_items = []
    for standard_col, user_col in mapping_report.items():
        mapping_items.append(f"- **{standard_col}** standard field mapped to original column: `{user_col}`")
    st.markdown("\n".join(mapping_items))

    st.markdown("---")
    st.markdown("**Previewing active database table:**")
    st.dataframe(df, use_container_width=True)