"""Utility for building SQL queries from natural language."""

from typing import Dict, List, Optional
import re


class QueryBuilder:
    """Helper class for SQL query construction."""
    
    @staticmethod
    def get_table_schema() -> Dict[str, List[str]]:
        """Get schema information for all tables.
        
        Returns:
            Dictionary mapping table names to their column lists
        """
        return {
            'schools_demographics': [
                'school_id', 'school_name', 'county', 'district',
                'total_students', 'low_income_percentage', 'class_size_avg',
                'has_stem_program', 'stem_program_rating'
            ],
            'schools_funding': [
                'school_id', 'per_pupil_funding', 'per_pupil_tech_spending',
                'total_funding', 'federal_funding', 'state_funding'
            ],
            'schools_performance': [
                'school_id', 'graduation_rate', 'test_scores_avg',
                'college_readiness_score', 'attendance_rate', 'teacher_student_ratio'
            ]
        }
    
    @staticmethod
    def validate_sql(query: str) -> bool:
        """Basic SQL validation.
        
        Args:
            query: SQL query string
            
        Returns:
            True if query appears safe, False otherwise
        """
        # Basic safety checks
        dangerous_keywords = ['DROP', 'DELETE', 'TRUNCATE', 'ALTER', 'CREATE', 'INSERT', 'UPDATE']
        query_upper = query.upper().strip()
        
        # Allow SELECT statements only
        if not query_upper.startswith('SELECT'):
            return False
        
        # Check for dangerous keywords
        for keyword in dangerous_keywords:
            if keyword in query_upper and keyword != 'CREATE' and 'INDEX' not in query_upper:
                return False
        
        return True

