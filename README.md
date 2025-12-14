# Education Insights & Resource Recommender Agent System

A conversational agent system that helps parents, educators, and public officials query education data to identify needs, compare resources, and prioritize interventions.

## Overview

This system transforms static education data into actionable intelligence through a multi-agent architecture:

- **Root Agent**: Greets users and interprets education-related queries
- **Data Agent**: Queries DuckDB datasets for schools, performance, and funding
- **Insights Agent**: Summarizes patterns and provides comparisons or recommendations

## Technology Stack

### Local Alternatives to Google Cloud Services

- **BigQuery** → **DuckDB** (analytical SQL database)
- **ADK (Agent Development Kit)** → **LangChain + LangGraph** (agent orchestration)
- **Agent Engine** → **Local CLI application** with async coordination
- **A2A (Agent-to-Agent)** → **Python asyncio** message passing

### Dependencies

- Python 3.10+
- DuckDB for data storage and querying
- LangChain for agent framework and LLM integration
- pandas for data manipulation
- Rich for enhanced CLI output

## Setup Instructions

### 1. Install Dependencies

```bash
pip install -r requirements.txt
```

### 2. Configure API Keys

Copy the example environment file and add your OpenAI API key:

```bash
cp .env.example .env
```

Edit `.env` and add your OpenAI API key:

```
OPENAI_API_KEY=your_actual_api_key_here
```

### 3. Initialize Data

The system will automatically create sample education data on first run. The data includes:

- School demographics (name, county, district, student counts, low-income percentages, class sizes, STEM programs)
- Funding data (per-pupil funding, technology spending, federal/state funding)
- Performance metrics (graduation rates, test scores, college readiness, attendance)

### 4. Run the Application

```bash
python main.py
```

## Usage Examples

The system supports natural language queries. Try these examples:

1. **Find schools with high low-income rates and low tech spending:**
   ```
   Find the five schools in the county with the highest rate of low-income students and the lowest per-pupil technology spending
   ```

2. **Find high-performing schools with low funding:**
   ```
   Find schools with high graduation rates despite below-average funding
   ```

3. **Find schools with strong STEM programs:**
   ```
   Find schools with strong STEM programs and low class sizes
   ```

## Project Structure

```
homework/
├── agents/              # Agent implementations
│   ├── base_agent.py   # Base agent class
│   ├── root_agent.py   # Root orchestrator agent
│   ├── data_agent.py   # Data query agent
│   └── insights_agent.py  # Insights generation agent
├── database/           # Database module
│   ├── database.py     # DuckDB wrapper
│   └── schema.sql      # Database schema
├── utils/              # Utility modules
│   ├── data_fetcher.py # Data fetching/creation
│   └── query_builder.py # SQL query utilities
├── data/               # Data files (CSV)
├── orchestrator.py     # Agent orchestration
├── main.py             # CLI application entry point
├── requirements.txt    # Python dependencies
├── .env.example        # Environment variables template
└── README.md           # This file
```

## How It Works

1. **User Query**: User enters a natural language query via CLI
2. **Root Agent**: Interprets the query and routes it appropriately
3. **Data Agent**: Translates natural language to SQL and queries DuckDB
4. **Insights Agent**: Analyzes the data, detects patterns, and generates recommendations
5. **Response**: Formatted results are displayed to the user

## Agent-to-Agent Communication (A2A)

Agents communicate asynchronously using Python's asyncio:

- Messages are passed between agents via async queues
- Root agent orchestrates the workflow
- Each agent processes messages independently
- Results flow: Root → Data Agent → Insights Agent → Root → User

## Features

- Natural language query interface
- Automatic SQL generation from queries
- Pattern detection in education data
- Actionable recommendations
- Multi-agent architecture with A2A communication
- Rich CLI output with formatted tables and panels

## Limitations & Future Enhancements

Current implementation includes:

- Synthetic sample data (can be replaced with real data from data.gov)
- Basic pattern detection (can be enhanced with ML models)
- Text-based CLI (can be extended to web interface)

### Stretch Goals (Not Yet Implemented)

- Multimodal inputs (image/video)
- Data visualization with charts or maps
- Evidence-based intervention recommendations
- Integration with multiple real-world datasets

## Troubleshooting

### "OPENAI_API_KEY not found"
- Make sure you've created a `.env` file with your API key
- Verify the key is valid and has sufficient credits

### "No data found"
- The system will automatically create sample data on first run
- Check that the `data/` directory exists and contains CSV files

### Database errors
- Ensure DuckDB is installed: `pip install duckdb`
- Check that data files are in the `data/` directory

## License

This project is created for educational purposes as part of a homework assignment.

