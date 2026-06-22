# AI Business Insights Assistant 📊🤖

An enterprise-grade **AI Business Insights Assistant** that automates the tedious process of report generation. Managers can simply upload a Sales CSV or Excel spreadsheet, and the assistant automatically parses the data, displays interactive KPI dashboards, executes custom SQL queries, generates detailed business trend reports (with SWOT analysis), and enables conversational business intelligence (Chat with your Data) using OpenAI.

---

## 🚀 Features

1. **Smart File Upload**: Supports both `.csv` and `.xlsx` files. Automatically maps user columns (e.g., date, revenue, profit, categories) into standard metrics.
2. **Automated KPI Dashboard**: Instantly displays vital metrics:
   - Total Revenue
   - Total Profit & Profit Margin (%)
   - Total Orders & Average Order Value (AOV)
   - Dynamic interactive Plotly charts (Sales over time, category breakdowns, regional sales, top customers/products).
3. **AI Recommendations Engine**: Utilizes OpenAI GPT models to analyze the data and generate:
   - Executive Summary
   - SWOT Analysis (Strengths, Weaknesses, Opportunities, Threats)
   - Actionable Operational Recommendations
4. **Conversational BI (Chat with Data)**: Chat interface to ask questions about your data in plain English. The AI translates questions into Python/SQL, executes them, and reports back.
5. **SQL Query Lab**: An interactive playground where users can write direct SQL queries against the uploaded sales data.
6. **Export Reports**: Generate and download ready-to-use business intelligence reports.

---

## 🛠️ Tech Stack

* **Frontend & Dashboard**: [Streamlit](https://streamlit.io/)
* **Data Processing**: [Pandas](https://pandas.pydata.org/), [NumPy](https://numpy.org/)
* **Database Engine**: [SQLite](https://www.sqlite.org/) (In-memory, via Python's standard `sqlite3`)
* **Visualizations**: [Plotly Express](https://plotly.com/python/)
* **AI Core**: [OpenAI API](https://platform.openai.com/)

---

## 📂 Project Structure

```text
ai_business_insights_assistant/
│
├── app.py                  # Main Streamlit application and UI
├── data_processor.py       # Columns mapping, cleaning, and metric calculations
├── ai_agent.py             # OpenAI API prompt templates and LLM orchestration
├── database.py             # SQLite helper for loading data and executing queries
├── sample_sales.csv        # Dummy sales dataset for instant testing
├── requirements.txt        # Package dependencies
└── README.md               # Setup and usage documentation (this file)
```

---

## ⚙️ Installation & Setup

Follow these steps to run the project locally in **VS Code**:

### 1. Prerequisites
Ensure you have the following installed on your machine:
* **Python** (version 3.9 or higher)
* **VS Code** (with the Python extension installed)
* An **OpenAI API Key** (Get one from [OpenAI Platform](https://platform.openai.com/))

### 2. Open in VS Code
Extract the ZIP archive and open the folder `ai_business_insights_assistant` in VS Code:
```bash
# In your terminal
cd path/to/ai_business_insights_assistant
code .
```

### 3. Create a Virtual Environment (Recommended)
Open a terminal in VS Code (``Ctrl + ` `` or ``Cmd + ` ``) and run:
```bash
# Windows
python -m venv venv
venv\Scripts\activate

# macOS / Linux
python3 -m venv venv
source venv/bin/activate
```

### 4. Install Dependencies
Install all required libraries using pip:
```bash
pip install -r requirements.txt
```

### 5. Configure your OpenAI API Key
You can configure your API key in one of two ways:
* **Option A (Easiest)**: Enter it directly in the app's sidebar when it runs.
* **Option B (Environment Variable)**: Create a `.env` file in the root folder:
  ```text
  OPENAI_API_KEY=your-api-key-here
  ```
  Or set it in your terminal:
  ```bash
  # Windows CMD
  set OPENAI_API_KEY=your-api-key-here
  # Windows PowerShell
  $env:OPENAI_API_KEY="your-api-key-here"
  # macOS/Linux
  export OPENAI_API_KEY="your-api-key-here"
  ```

---

## 🏃‍♂️ How to Run the App

Launch the Streamlit app from your virtual environment terminal:
```bash
streamlit run app.py
```

The app will compile and automatically open a new window in your default browser at `http://localhost:8501`.

---

## 📈 Testing with Sample Data
1. Drag and drop the `sample_sales.csv` file included in this directory into the file uploader.
2. Enter your OpenAI API key in the sidebar if you haven't set it in your environment variables.
3. Explore the automated charts, generate a SWOT analysis, run custom SQL queries, or ask the AI:
   - *"Which product category has the highest sales but lowest profit margin?"*
   - *"Give me a summary of our top 3 performing regions."*
   - *"Are sales trending up or down month-over-month?"*

---

## 🛡️ License
This project is open-source and available under the MIT License.