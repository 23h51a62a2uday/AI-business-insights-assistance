import openai
import json
import pandas as pd
from database import execute_sql_query

def generate_strategic_report(api_key, kpis, aggregations, model="gpt-4o-mini"):
    """
    Generates a high-quality Markdown executive report using OpenAI's model.
    """
    client = openai.OpenAI(api_key=api_key)

    # Structure data as concise summaries for the prompt to save token space
    cat_summary_str = aggregations['category_summary'].to_string(index=False)
    region_summary_str = aggregations['region_summary'].to_string(index=False)
    top_products_str = aggregations['top_products'][['Product', 'Sales', 'Profit']].to_string(index=False)
    monthly_trend_str = aggregations['monthly_trend'].to_string(index=False)

    prompt = f"""
    You are an elite Management Consultant and Chief Financial Officer. 
    Review the following business performance data for a sales department in 2025:

    --- CORE FINANCIAL KPIs ---
    - Total Revenue: ${kpis['Total Revenue']:,.2f}
    - Total Profit: ${kpis['Total Profit']:,.2f}
    - Overall Profit Margin: {kpis['Profit Margin']:.2f}%
    - Total Orders Placed: {kpis['Total Orders']:,}
    - Average Order Value (AOV): ${kpis['Average Order Value']:,.2f}
    - Total Units Sold: {kpis['Total Units Sold']:,}
    - Unique Customers: {kpis['Unique Customers']:,}

    --- REVENUE & PROFIT BY CATEGORY ---
    {cat_summary_str}

    --- REVENUE & PROFIT BY REGION ---
    {region_summary_str}

    --- MONTH-OVER-MONTH PERFORMANCE TREND ---
    {monthly_trend_str}

    --- TOP 10 BEST SELLING PRODUCTS ---
    {top_products_str}

    ------------------------
    Based on this data, draft a highly comprehensive, professional, and actionable "Sales & Strategic Operations Report". 
    Organize your response using clean, bold markdown headers:

    ### 1. Executive Summary
    Provide an elegant 2-3 paragraph overview of the business's current state. Detail whether the business is healthy, highlighting any critical discoveries or warnings.

    ### 2. Deep-Dive Financial Performance Analysis
    Analyze what is driving these financial figures. Contrast high-performing sectors with underperforming sectors. Comment on customer acquisition and buying behaviors indicated by the AOV and volume.

    ### 3. SWOT Analysis (Strengths, Weaknesses, Opportunities, Threats)
    Deliver a comprehensive SWOT analysis based *strictly* on the numbers above (e.g., look at category margin differences, regional performance disparities, seasonality peaks and valleys):
    * **Strengths**: What is working best?
    * **Weaknesses**: Where are the critical leakage points or negative margin segments?
    * **Opportunities**: How can we grow? (e.g. upselling top customers, expansion, product bundles)
    * **Threats**: External or structural risks (e.g. seasonality dependencies, single-category over-reliance).

    ### 4. Actionable Business Recommendations (KPI-driven)
    Provide exactly 5 highly-focused operational recommendations for executive leadership. Each recommendation must include:
    * **Objective**: What is the target?
    * **Evidence**: Cite the specific numbers from the tables that justify this action.
    * **Action Plan**: 2-3 step execution guidelines.
    * **Expected Impact**: Estimated financial or operational result.
    """

    try:
        response = client.chat.completions.create(
            model=model,
            messages=[
                {"role": "system", "content": "You are a professional business consultant that writes highly detailed, metrics-backed reports with no generic filler."},
                {"role": "user", "content": prompt}
            ],
            temperature=0.2
        )
        return response.choices[0].message.content
    except Exception as e:
        return f"Error communicating with OpenAI: {str(e)}"

def generate_sql_from_nl(api_key, user_question, schema_str, conversation_history, model="gpt-4o-mini"):
    """
    Translates a natural language question into a clean, read-only SQLite SELECT query.
    """
    client = openai.OpenAI(api_key=api_key)

    # System prompt strictly restricts output to a single SQLite block
    system_prompt = f"""
    You are an expert SQL Translator. Your sole task is to translate natural language questions into an executive-grade SQLite SELECT query based on the table schema provided.

    --- DATABASE SCHEMA ---
    {schema_str}

    --- CRITICAL SQL RULES ---
    1. Only write valid SQLite compliant SELECT statements.
    2. The main table is 'sales'.
    3. Ensure column names with spaces or special symbols are properly wrapped in double quotes (e.g., \"Order ID\", \"Sales ($)\", \"Profit ($)\", etc.).
    4. Only return read-only SELECT queries. Do NOT write INSERT, UPDATE, DELETE, or DROP.
    5. Always format the query to return human-friendly results. Use ROUND(metric, 2) on decimal numbers.
    6. Ensure date queries use correct SQLite date modifiers if matching by month/year (e.g., strftime('%m', Date) = '12').
    7. Return ONLY the SQL block. No introductory remarks, no explanations. 
    Wrap the query strictly in ```sql and ``` blocks.
    """

    messages = [{"role": "system", "content": system_prompt}]

    # Append past conversation to keep context if relevant
    for msg in conversation_history[-5:]: # Lookback at last 5 turns
        messages.append({"role": msg["role"], "content": msg["content"]})

    messages.append({"role": "user", "content": f"Write an SQL query to answer this question: {user_question}"})

    try:
        response = client.chat.completions.create(
            model=model,
            messages=messages,
            temperature=0.0
        )
        output = response.choices[0].message.content.strip()

        # Parse out the SQL block
        if "```sql" in output:
            sql_query = output.split("```sql")[1].split("```")[0].strip()
        elif "```" in output:
            sql_query = output.split("```")[1].split("```")[0].strip()
        else:
            sql_query = output

        return sql_query
    except Exception as e:
        raise RuntimeError(f"Error generating SQL: {str(e)}")

def formulate_business_answer(api_key, user_question, sql_query, result_df, conversation_history, model="gpt-4o-mini"):
    """
    Takes the SQL query results and formats a highly professional, manager-friendly answer.
    """
    client = openai.OpenAI(api_key=api_key)

    result_str = result_df.to_string() if not result_df.empty else "No results found (0 rows returned)."

    prompt = f"""
    You are a helpful AI Business Intelligence Analyst.
    A manager asked the following question: \"{user_question}\"

    To answer this, you successfully executed this SQL query against the database:
    ```sql
    {sql_query}
    ```

    The database returned the following result:
    ```text
    {result_str}
    ```

    Please formulate a friendly, professional, and analytical business answer.
    - Summarize the results clearly in plain English.
    - Mention any notable figures, outliers, or insights derived from this result.
    - Keep it crisp, clean, and formatting-optimized for business managers (using bullet points where helpful).
    - If the result is empty, explain why that might be (e.g., no entries match the filter criteria).
    """

    messages = [{"role": "system", "content": "You are a professional business data analyst."}]
    for msg in conversation_history[-5:]:
        messages.append({"role": msg["role"], "content": msg["content"]})

    messages.append({"role": "user", "content": prompt})

    try:
        response = client.chat.completions.create(
            model=model,
            messages=messages,
            temperature=0.2
        )
        return response.choices[0].message.content
    except Exception as e:
        return f"Error formulating answer: {str(e)}"

def run_agentic_data_chat(api_key, user_question, schema_str, conn, conversation_history, model="gpt-4o-mini"):
    """
    Orchestrates the agentic data chat loop:
    1. Translate user question into SQL.
    2. Execute SQL against database.
    3. (Self-Correction loop if query fails once)
    4. Pass query and results back to OpenAI to draft a human-centric response.
    """
    try:
        # Step 1: Generate SQL query
        sql_query = generate_sql_from_nl(api_key, user_question, schema_str, conversation_history, model)

        # Step 2: Attempt Execution
        try:
            result_df = execute_sql_query(sql_query, conn)
        except Exception as err:
            # Step 3: Self-correction attempt
            correction_prompt = f"""
            An error occurred when executing your previous SQL query on an in-memory SQLite database.

            Original Question: {user_question}
            Generated Query: {sql_query}
            Error Message: {str(err)}

            Please correct the SQLite syntax or table column names based on the schema:
            {schema_str}

            Return ONLY the corrected SQL query inside a ```sql ... ``` block.
            """
            client = openai.OpenAI(api_key=api_key)
            correction_response = client.chat.completions.create(
                model=model,
                messages=[
                    {"role": "system", "content": "You are an expert database debugger. Fix the SQL and output ONLY the corrected SQL block."},
                    {"role": "user", "content": correction_prompt}
                ],
                temperature=0.0
            )
            corrected_output = correction_response.choices[0].message.content.strip()

            if "```sql" in corrected_output:
                sql_query = corrected_output.split("```sql")[1].split("```")[0].strip()
            elif "```" in corrected_output:
                sql_query = corrected_output.split("```")[1].split("```")[0].strip()
            else:
                sql_query = corrected_output

            # Re-execute corrected SQL
            result_df = execute_sql_query(sql_query, conn)

        # Step 4: Formulate the final text answer
        final_answer = formulate_business_answer(api_key, user_question, sql_query, result_df, conversation_history, model)

        return {
            "success": True,
            "sql": sql_query,
            "data": result_df,
            "answer": final_answer
        }
    except Exception as e:
        return {
            "success": False,
            "error_msg": str(e),
            "answer": f"⚠️ I ran into an error trying to process that request. The SQL translator or query engine reported:\n\n`{str(e)}`\n\nCould you try rephrasing your question or checking column names?"
        }