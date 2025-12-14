"""Data Agent for querying education databases."""

from typing import Dict, Any, Optional
import pandas as pd
from .base_agent import BaseAgent
from database.database import EducationDatabase
from utils.query_builder import QueryBuilder
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class DataAgent(BaseAgent):
    """Agent responsible for querying education data from DuckDB."""
    
    def __init__(self, database: EducationDatabase, llm_model: Optional[str] = None):
        """Initialize Data Agent.
        
        Args:
            database: EducationDatabase instance
            llm_model: Optional LLM model name
        """
        super().__init__("DataAgent", llm_model)
        self.database = database
        self.query_builder = QueryBuilder()
        self.schema_info = self.query_builder.get_table_schema()
    
    async def handle_message(self, message: Dict[str, Any]) -> Any:
        """Handle data query requests.
        
        Args:
            message: Message dictionary with 'query' field containing natural language query
            
        Returns:
            Query results as dictionary with 'data' (DataFrame) and 'sql' (query string)
        """
        user_query = message.get('query', '')
        logger.info(f"DataAgent received query: {user_query}")
        
        # Generate SQL from natural language
        sql_query = await self._generate_sql(user_query)
        
        if not sql_query:
            return {
                'error': 'Could not generate SQL query from the request',
                'data': None,
                'sql': None
            }
        
        # Validate SQL
        if not self.query_builder.validate_sql(sql_query):
            return {
                'error': 'Generated SQL query failed validation',
                'data': None,
                'sql': sql_query
            }
        
        # Execute query
        try:
            results_df = self.database.execute_query(sql_query)
            logger.info(f"Query returned {len(results_df)} rows")
            
            return {
                'data': results_df.to_dict('records') if not results_df.empty else [],
                'sql': sql_query,
                'row_count': len(results_df),
                'columns': list(results_df.columns) if not results_df.empty else []
            }
        except Exception as e:
            logger.error(f"Query execution error: {e}")
            return {
                'error': str(e),
                'data': None,
                'sql': sql_query
            }
    
    async def _generate_sql(self, natural_language_query: str) -> Optional[str]:
        """Generate SQL query from natural language using LLM.
        
        Args:
            natural_language_query: User's natural language query
            
        Returns:
            SQL query string or None if generation fails
        """
        schema_prompt = self._build_schema_prompt()
        
        system_prompt = """You are a SQL query generator for an education database. 
Generate valid SQL SELECT queries based on natural language requests.
Only generate SELECT queries - never DROP, DELETE, INSERT, UPDATE, or ALTER statements.
Return only the SQL query, no explanations."""

        user_prompt = f"""Database Schema:
{schema_prompt}

User Query: {natural_language_query}

Generate a SQL SELECT query that answers this question. Return only the SQL query."""

        try:
            sql_query = self.call_llm(
                [{'role': 'user', 'content': user_prompt}],
                system_prompt=system_prompt
            )
            
            # Clean up the SQL query (remove markdown code blocks if present)
            sql_query = sql_query.strip()
            if sql_query.startswith('```sql'):
                sql_query = sql_query[6:]
            if sql_query.startswith('```'):
                sql_query = sql_query[3:]
            if sql_query.endswith('```'):
                sql_query = sql_query[:-3]
            sql_query = sql_query.strip()
            
            return sql_query
        except Exception as e:
            logger.error(f"Error generating SQL: {e}")
            # Fallback to simple pattern matching
            return self._fallback_sql_generation(natural_language_query)
    
    def _build_schema_prompt(self) -> str:
        """Build schema description for LLM prompt.
        
        Returns:
            Formatted schema description string
        """
        schema_lines = ["Available tables and columns:\n"]
        
        for table_name, columns in self.schema_info.items():
            schema_lines.append(f"Table: {table_name}")
            schema_lines.append(f"  Columns: {', '.join(columns)}")
            schema_lines.append("")
        
        schema_lines.append("""
IMPORTANT: All tables are joined using school_id. When selecting columns from multiple tables, you MUST use JOINs.

Example JOIN syntax:
  SELECT d.school_name, p.graduation_rate, f.per_pupil_funding
  FROM schools_demographics d
  JOIN schools_performance p ON d.school_id = p.school_id
  JOIN schools_funding f ON d.school_id = f.school_id
  WHERE p.graduation_rate > 85

Common query patterns:
- ALWAYS join tables using school_id when selecting from multiple tables
- Use aggregate functions (COUNT, AVG, MAX, MIN, SUM) for statistics
- Filter with WHERE clauses
- Sort with ORDER BY
- Limit results with LIMIT
- Use table aliases (d for demographics, f for funding, p for performance)
""")
        
        return "\n".join(schema_lines)
    
    def _fallback_sql_generation(self, query: str) -> Optional[str]:
        """Fallback SQL generation using simple pattern matching.
        
        Args:
            query: Natural language query
            
        Returns:
            Basic SQL query or None
        """
        query_lower = query.lower()
        
        # Simple pattern matching for common queries
        if 'low income' in query_lower and 'tech spending' in query_lower:
            return """
                SELECT d.school_id, d.school_name, d.county, d.low_income_percentage, 
                       f.per_pupil_tech_spending, f.per_pupil_funding
                FROM schools_demographics d
                JOIN schools_funding f ON d.school_id = f.school_id
                WHERE d.low_income_percentage > 50
                ORDER BY d.low_income_percentage DESC, f.per_pupil_tech_spending ASC
                LIMIT 5
            """
        elif 'graduation rate' in query_lower and 'funding' in query_lower:
            return """
                SELECT d.school_id, d.school_name, d.county, p.graduation_rate, 
                       f.per_pupil_funding, f.total_funding
                FROM schools_demographics d
                JOIN schools_performance p ON d.school_id = p.school_id
                JOIN schools_funding f ON d.school_id = f.school_id
                WHERE p.graduation_rate > 85 AND f.per_pupil_funding < 10000
                ORDER BY p.graduation_rate DESC
            """
        elif 'stem' in query_lower and 'class size' in query_lower:
            return """
                SELECT d.school_id, d.school_name, d.county, d.has_stem_program, 
                       d.stem_program_rating, d.class_size_avg
                FROM schools_demographics d
                WHERE d.has_stem_program = true AND d.class_size_avg < 25
                ORDER BY d.stem_program_rating DESC NULLS LAST, d.class_size_avg ASC
            """
        
        # Default: return all schools
        return "SELECT * FROM schools_demographics LIMIT 10"
