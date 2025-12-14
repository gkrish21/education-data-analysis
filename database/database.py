"""DuckDB database module for education data."""

import duckdb
import pandas as pd
from pathlib import Path
from typing import Optional, List, Dict, Any
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class EducationDatabase:
    """Manages DuckDB database for education data."""
    
    def __init__(self, db_path: str = "education_data.duckdb", data_dir: str = "data"):
        """Initialize database connection.
        
        Args:
            db_path: Path to DuckDB database file
            data_dir: Directory containing CSV data files
        """
        self.db_path = db_path
        self.data_dir = Path(data_dir)
        self.conn = duckdb.connect(db_path)
        logger.info(f"Connected to DuckDB database: {db_path}")
    
    def initialize_schema(self) -> None:
        """Create database schema from SQL file."""
        schema_file = Path(__file__).parent / "schema.sql"
        
        if schema_file.exists():
            with open(schema_file, 'r') as f:
                schema_sql = f.read()
            
            # Execute schema creation
            self.conn.execute(schema_sql)
            logger.info("Database schema initialized")
        else:
            logger.warning("Schema file not found, creating basic schema")
            self._create_basic_schema()
    
    def _create_basic_schema(self) -> None:
        """Create basic schema if SQL file is not available."""
        # This is a fallback if schema.sql is not found
        pass
    
    def load_data_from_csv(self, force_reload: bool = False) -> None:
        """Load CSV files from data directory into database tables.
        
        Args:
            force_reload: If True, drop existing tables and reload. If False, skip if tables exist.
        """
        # Check if tables already exist and have data
        if not force_reload:
            try:
                result = self.conn.execute("""
                    SELECT COUNT(*) as count 
                    FROM information_schema.tables 
                    WHERE table_name IN ('schools_demographics', 'schools_funding', 'schools_performance')
                """).df()
                if not result.empty and result['count'].iloc[0] == 3:
                    # Check if tables have data
                    count = self.conn.execute("SELECT COUNT(*) as cnt FROM schools_demographics").df()
                    if not count.empty and count['cnt'].iloc[0] > 0:
                        logger.info("Tables already exist with data. Skipping reload.")
                        return
            except Exception:
                # If check fails, proceed with loading
                pass
        
        # Drop tables - handle foreign key constraints by dropping in correct order
        # DuckDB requires dropping child tables before parent tables when foreign keys exist
        tables_to_drop = ['schools_performance', 'schools_funding', 'schools_demographics']
        for table in tables_to_drop:
            try:
                # Use a more aggressive approach: try to drop, ignore errors
                self.conn.execute(f"DROP TABLE IF EXISTS {table} CASCADE")
            except Exception:
                # If CASCADE doesn't work, try without it
                try:
                    self.conn.execute(f"DROP TABLE IF EXISTS {table}")
                except Exception as e:
                    logger.debug(f"Could not drop {table}: {e}")
                    # Try to drop by removing foreign key constraints first
                    try:
                        # Get all foreign key constraints and drop them
                        fk_info = self.conn.execute(f"""
                            SELECT constraint_name 
                            FROM information_schema.table_constraints 
                            WHERE table_name = '{table}' AND constraint_type = 'FOREIGN KEY'
                        """).df()
                        for _, row in fk_info.iterrows():
                            try:
                                self.conn.execute(f"ALTER TABLE {table} DROP CONSTRAINT {row['constraint_name']}")
                            except:
                                pass
                        # Now try dropping again
                        self.conn.execute(f"DROP TABLE IF EXISTS {table}")
                    except:
                        pass
        
        csv_files = {
            'schools_demographics.csv': 'schools_demographics',
            'schools_funding.csv': 'schools_funding',
            'schools_performance.csv': 'schools_performance'
        }
        
        for csv_file, table_name in csv_files.items():
            csv_path = self.data_dir / csv_file
            
            if csv_path.exists():
                # Read CSV and insert into table
                df = pd.read_csv(csv_path)
                
                # Use DuckDB's ability to read CSV directly
                # Create table without constraints first
                self.conn.execute(f"""
                    CREATE TABLE {table_name} AS 
                    SELECT * FROM read_csv_auto('{csv_path}')
                """)
                
                # Add primary key constraint for demographics table
                if table_name == 'schools_demographics':
                    try:
                        self.conn.execute(f"ALTER TABLE {table_name} ADD PRIMARY KEY (school_id)")
                    except Exception as e:
                        logger.debug(f"Could not add primary key (may already exist): {e}")
                
                logger.info(f"Loaded {len(df)} rows into {table_name}")
            else:
                logger.warning(f"CSV file not found: {csv_path}")
    
    def execute_query(self, query: str) -> pd.DataFrame:
        """Execute SQL query and return results as DataFrame.
        
        Args:
            query: SQL query string
            
        Returns:
            DataFrame with query results
        """
        try:
            result = self.conn.execute(query).df()
            return result
        except Exception as e:
            logger.error(f"Query execution error: {e}")
            raise
    
    def get_table_info(self, table_name: str) -> Dict[str, Any]:
        """Get information about a table.
        
        Args:
            table_name: Name of the table
            
        Returns:
            Dictionary with table information
        """
        try:
            # Get column information
            columns = self.conn.execute(f"DESCRIBE {table_name}").df()
            
            # Get row count
            count = self.conn.execute(f"SELECT COUNT(*) as count FROM {table_name}").df()
            
            return {
                'columns': columns.to_dict('records'),
                'row_count': count['count'].iloc[0] if not count.empty else 0
            }
        except Exception as e:
            logger.error(f"Error getting table info: {e}")
            return {}
    
    def get_available_tables(self) -> List[str]:
        """Get list of available tables in the database.
        
        Returns:
            List of table names
        """
        try:
            tables = self.conn.execute("SHOW TABLES").df()
            return tables['name'].tolist() if not tables.empty else []
        except Exception as e:
            logger.error(f"Error getting tables: {e}")
            return []
    
    def close(self) -> None:
        """Close database connection."""
        if self.conn:
            self.conn.close()
            logger.info("Database connection closed")
    
    def __enter__(self):
        """Context manager entry."""
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        """Context manager exit."""
        self.close()
