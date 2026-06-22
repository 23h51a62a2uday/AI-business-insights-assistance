import pandas as pd
import numpy as np

def load_data(file_wrapper):
    """
    Loads data from an uploaded CSV or Excel file into a Pandas DataFrame.
    """
    try:
        # Determine file type based on name
        file_name = file_wrapper.name.lower()
        if file_name.endswith('.csv'):
            df = pd.read_csv(file_wrapper)
        elif file_name.endswith(('.xlsx', '.xls')):
            df = pd.read_excel(file_wrapper)
        else:
            raise ValueError("Unsupported file format. Please upload a CSV or Excel file.")
        return df
    except Exception as e:
        raise RuntimeError(f"Error reading file: {str(e)}")

def standardize_columns(df):
    """
    Fuzzy maps user columns to standard names and formats data types.
    Maps:
      - Order Date / Date -> 'Date'
      - Sales / Revenue / Amount -> 'Sales'
      - Profit / Earnings -> 'Profit'
      - Quantity / Qty -> 'Quantity'
      - Product Category / Category / Product Group -> 'Category'
      - Region / Location / Territory -> 'Region'
      - Customer Name / Customer -> 'Customer'
      - Product Name / Product / Item -> 'Product'
    """
    col_mapping = {}

    # Define mapping dictionary of lists of potential column sub-strings (lowercase)
    mappings = {
        'Date': ['date', 'day', 'time', 'period'],
        'Sales': ['sales', 'revenue', 'amount', 'turnover', 'sales ($)', 'revenue ($)'],
        'Profit': ['profit', 'earnings', 'margin ($)', 'net margin', 'profit ($)'],
        'Quantity': ['quantity', 'qty', 'count', 'units', 'volume'],
        'Category': ['category', 'sub-category', 'group', 'class', 'segment'],
        'Region': ['region', 'location', 'territory', 'zone', 'state', 'country'],
        'Customer': ['customer', 'client', 'buyer', 'buyer name'],
        'Product': ['product', 'item', 'product name', 'description']
    }

    for target, aliases in mappings.items():
        matched = False
        for col in df.columns:
            col_lower = str(col).lower().strip()
            # Direct exact match check
            if col_lower == target.lower():
                col_mapping[col] = target
                matched = True
                break

        if not matched:
            # Sub-string/fuzzy match check
            for col in df.columns:
                col_lower = str(col).lower().strip()
                if any(alias in col_lower for alias in aliases):
                    # To avoid double mapping, ensure we don't overwrite if already mapped
                    if col not in col_mapping:
                        col_mapping[col] = target
                        break

    # Rename matched columns
    cleaned_df = df.rename(columns=col_mapping)

    # Add standardized/fallback columns if they don't exist to prevent crash
    required_cols = ['Date', 'Sales', 'Profit', 'Quantity', 'Category', 'Region', 'Customer', 'Product']
    fallback_mappings = {}

    for r_col in required_cols:
        if r_col not in cleaned_df.columns:
            # Look for closest numeric column for Sales/Profit/Quantity if missing
            numeric_cols = cleaned_df.select_dtypes(include=[np.number]).columns
            text_cols = cleaned_df.select_dtypes(include=[object, 'category']).columns

            if r_col in ['Sales', 'Profit'] and len(numeric_cols) > 0:
                col_to_use = numeric_cols[0] if r_col == 'Sales' else (numeric_cols[1] if len(numeric_cols) > 1 else numeric_cols[0])
                cleaned_df[r_col] = cleaned_df[col_to_use]
                fallback_mappings[r_col] = f"Derived from '{col_to_use}'"
            elif r_col == 'Quantity' and len(numeric_cols) > 0:
                cleaned_df[r_col] = cleaned_df[numeric_cols[-1]]
                fallback_mappings[r_col] = f"Derived from '{numeric_cols[-1]}'"
            elif r_col == 'Date':
                # Look for a datetime-like column or create a mock index date
                datetime_cols = [c for c in cleaned_df.columns if 'date' in str(c).lower()]
                if datetime_cols:
                    cleaned_df[r_col] = pd.to_datetime(cleaned_df[datetime_cols[0]], errors='coerce')
                    fallback_mappings[r_col] = f"Parsed from '{datetime_cols[0]}'"
                else:
                    cleaned_df[r_col] = pd.date_range(start='2025-01-01', periods=len(cleaned_df), freq='D')
                    fallback_mappings[r_col] = "Auto-generated sequence dates"
            elif r_col in ['Category', 'Region', 'Customer', 'Product'] and len(text_cols) > 0:
                col_idx = ['Category', 'Region', 'Customer', 'Product'].index(r_col) % len(text_cols)
                cleaned_df[r_col] = cleaned_df[text_cols[col_idx]]
                fallback_mappings[r_col] = f"Derived from '{text_cols[col_idx]}'"
            else:
                # Absolute fallbacks
                if r_col in ['Sales', 'Profit']:
                    cleaned_df[r_col] = 100.0
                elif r_col == 'Quantity':
                    cleaned_df[r_col] = 1
                elif r_col == 'Date':
                    cleaned_df[r_col] = pd.to_datetime('2025-01-01')
                else:
                    cleaned_df[r_col] = f"General {r_col}"
                fallback_mappings[r_col] = "Default static value"

    # Clean and cast columns to appropriate data types
    try:
        cleaned_df['Date'] = pd.to_datetime(cleaned_df['Date'], errors='coerce')
        # Fill missing dates with forward fill, then backward fill, then epoch
        cleaned_df['Date'] = cleaned_df['Date'].ffill().bfill().fillna(pd.to_datetime('2025-01-01'))
    except Exception:
        cleaned_df['Date'] = pd.date_range(start='2025-01-01', periods=len(cleaned_df), freq='D')

    for num_col in ['Sales', 'Profit']:
        # If string, remove currencies, commas, and parentheses
        if cleaned_df[num_col].dtype == object:
            cleaned_df[num_col] = cleaned_df[num_col].astype(str).str.replace('$', '', regex=False)
            cleaned_df[num_col] = cleaned_df[num_col].str.replace(',', '', regex=False)
            cleaned_df[num_col] = cleaned_df[num_col].str.replace('(', '-', regex=False).str.replace(')', '', regex=False)
        cleaned_df[num_col] = pd.to_numeric(cleaned_df[num_col], errors='coerce').fillna(0.0)

    cleaned_df['Quantity'] = pd.to_numeric(cleaned_df['Quantity'], errors='coerce').fillna(1).astype(int)

    # Fill remaining text object column NaNs with 'Unknown'
    text_cols_to_fill = ['Category', 'Region', 'Customer', 'Product']
    for t_col in text_cols_to_fill:
        cleaned_df[t_col] = cleaned_df[t_col].fillna('Unknown').astype(str)

    # Return the clean dataframe alongside mapped aliases and fallback descriptions
    summary_mapping = {v: k for k, v in col_mapping.items()}
    summary_mapping.update({k: f"{v} (fallback)" for k, v in fallback_mappings.items() if k not in summary_mapping})

    return cleaned_df, summary_mapping

def calculate_kpis(df):
    """
    Computes primary high-level financial KPIs from the standardized dataframe.
    """
    total_revenue = float(df['Sales'].sum())
    total_profit = float(df['Profit'].sum())

    # Overall profit margin
    profit_margin = (total_profit / total_revenue) * 100 if total_revenue > 0 else 0.0

    # Orders count (can be unique order IDs or row count if not present)
    order_col = [c for c in df.columns if 'order id' in str(c).lower() or 'invoice' in str(c).lower()]
    if order_col:
        total_orders = int(df[order_col[0]].nunique())
    else:
        total_orders = len(df)

    aov = total_revenue / total_orders if total_orders > 0 else 0.0
    total_items = int(df['Quantity'].sum())
    unique_customers = int(df['Customer'].nunique())

    return {
        "Total Revenue": total_revenue,
        "Total Profit": total_profit,
        "Profit Margin": profit_margin,
        "Total Orders": total_orders,
        "Average Order Value": aov,
        "Total Units Sold": total_items,
        "Unique Customers": unique_customers
    }

def get_aggregations(df):
    """
    Computes secondary aggregations for standard dashboard visualizations.
    """
    # 1. Sales & Profit by Category
    cat_summary = df.groupby('Category', as_index=False).agg({
        'Sales': 'sum',
        'Profit': 'sum',
        'Quantity': 'sum'
    }).sort_values(by='Sales', ascending=False)

    # 2. Sales & Profit by Region
    region_summary = df.groupby('Region', as_index=False).agg({
        'Sales': 'sum',
        'Profit': 'sum'
    }).sort_values(by='Sales', ascending=False)

    # 3. Monthly Sales & Profit Trend
    # Reset index for plotly time-series representation
    trend_df = df.copy()
    trend_df['YearMonth'] = trend_df['Date'].dt.to_period('M')
    monthly_trend = trend_df.groupby('YearMonth', as_index=False).agg({
        'Sales': 'sum',
        'Profit': 'sum'
    })
    # Convert Period index back to String for json/plotting compatibility
    monthly_trend['YearMonth'] = monthly_trend['YearMonth'].astype(str)

    # 4. Top 10 Products by Sales
    top_products = df.groupby('Product', as_index=False).agg({
        'Sales': 'sum',
        'Profit': 'sum',
        'Quantity': 'sum'
    }).sort_values(by='Sales', ascending=False).head(10)

    # 5. Top 10 Customers by Sales
    top_customers = df.groupby('Customer', as_index=False).agg({
        'Sales': 'sum',
        'Profit': 'sum'
    }).sort_values(by='Sales', ascending=False).head(10)

    return {
        "category_summary": cat_summary,
        "region_summary": region_summary,
        "monthly_trend": monthly_trend,
        "top_products": top_products,
        "top_customers": top_customers
    }