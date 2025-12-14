"""Insights Agent for analyzing data and generating recommendations."""

from typing import Dict, Any, Optional, List
import pandas as pd
from .base_agent import BaseAgent
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class InsightsAgent(BaseAgent):
    """Agent responsible for analyzing data and generating insights."""
    
    def __init__(self, llm_model: Optional[str] = None):
        """Initialize Insights Agent.
        
        Args:
            llm_model: Optional LLM model name
        """
        super().__init__("InsightsAgent", llm_model)
    
    async def handle_message(self, message: Dict[str, Any]) -> Any:
        """Analyze data and generate insights.
        
        Args:
            message: Message dictionary with 'data' field containing query results
            
        Returns:
            Dictionary with insights, patterns, and recommendations
        """
        data = message.get('data', [])
        original_query = message.get('original_query', '')
        sql_query = message.get('sql', '')
        
        if not data:
            return {
                'insights': 'No data available to analyze',
                'patterns': [],
                'recommendations': []
            }
        
        logger.info(f"InsightsAgent analyzing {len(data)} records")
        
        # Convert to DataFrame for analysis
        df = pd.DataFrame(data)
        
        # Generate insights using LLM
        insights = await self._generate_insights(df, original_query, sql_query)
        
        # Detect patterns
        patterns = self._detect_patterns(df)
        
        # Generate recommendations
        recommendations = await self._generate_recommendations(df, original_query, patterns)
        
        return {
            'insights': insights,
            'patterns': patterns,
            'recommendations': recommendations,
            'summary_stats': self._calculate_summary_stats(df)
        }
    
    async def _generate_insights(self, df: pd.DataFrame, query: str, sql: str) -> str:
        """Generate natural language insights from data.
        
        Args:
            df: DataFrame with query results
            query: Original user query
            sql: SQL query that generated the data
            
        Returns:
            Natural language insights string
        """
        if df.empty:
            return "No data found matching the query criteria."
        
        # Prepare data summary for LLM
        data_summary = f"""
Data Summary:
- Number of records: {len(df)}
- Columns: {', '.join(df.columns)}
- Sample statistics:
{df.describe().to_string() if len(df) > 0 else 'N/A'}

First few rows:
{df.head(10).to_string()}
"""
        
        system_prompt = """You are an education data analyst. Analyze the provided data and generate 
clear, actionable insights. Focus on patterns, trends, and implications for education policy and resource allocation."""
        
        user_prompt = f"""Original Query: {query}
SQL Query: {sql}

{data_summary}

Provide a concise analysis of this data, highlighting key findings and what they mean for education stakeholders."""
        
        try:
            insights = self.call_llm(
                [{'role': 'user', 'content': user_prompt}],
                system_prompt=system_prompt
            )
            return insights
        except Exception as e:
            logger.error(f"Error generating insights: {e}")
            return self._fallback_insights(df, query)
    
    def _detect_patterns(self, df: pd.DataFrame) -> List[Dict[str, Any]]:
        """Detect patterns in the data.
        
        Args:
            df: DataFrame to analyze
            
        Returns:
            List of pattern dictionaries
        """
        patterns = []
        
        if df.empty:
            return patterns
        
        # Pattern: Correlation between funding and performance
        if 'per_pupil_funding' in df.columns and 'graduation_rate' in df.columns:
            correlation = df['per_pupil_funding'].corr(df['graduation_rate'])
            if abs(correlation) > 0.3:
                patterns.append({
                    'type': 'correlation',
                    'description': f"Funding and graduation rate correlation: {correlation:.2f}",
                    'strength': 'strong' if abs(correlation) > 0.6 else 'moderate'
                })
        
        # Pattern: Low-income and tech spending
        if 'low_income_percentage' in df.columns and 'per_pupil_tech_spending' in df.columns:
            avg_tech_spending = df['per_pupil_tech_spending'].mean()
            high_income_schools = df[df['low_income_percentage'] < 50]
            low_income_schools = df[df['low_income_percentage'] >= 50]
            
            if not high_income_schools.empty and not low_income_schools.empty:
                high_income_avg = high_income_schools['per_pupil_tech_spending'].mean()
                low_income_avg = low_income_schools['per_pupil_tech_spending'].mean()
                
                if low_income_avg < high_income_avg * 0.8:
                    patterns.append({
                        'type': 'disparity',
                        'description': f"Low-income schools have {((high_income_avg - low_income_avg) / high_income_avg * 100):.1f}% less tech spending on average",
                        'impact': 'high'
                    })
        
        # Pattern: Class size and performance
        if 'class_size_avg' in df.columns and 'graduation_rate' in df.columns:
            small_classes = df[df['class_size_avg'] < 20]
            large_classes = df[df['class_size_avg'] >= 25]
            
            if not small_classes.empty and not large_classes.empty:
                small_avg_grad = small_classes['graduation_rate'].mean()
                large_avg_grad = large_classes['graduation_rate'].mean()
                
                if small_avg_grad > large_avg_grad:
                    patterns.append({
                        'type': 'performance',
                        'description': f"Schools with smaller classes (<20) have {small_avg_grad - large_avg_grad:.1f}% higher graduation rates",
                        'evidence': 'strong'
                    })
        
        return patterns
    
    async def _generate_recommendations(self, df: pd.DataFrame, query: str, patterns: List[Dict]) -> List[str]:
        """Generate actionable recommendations.
        
        Args:
            df: DataFrame with data
            query: Original user query
            patterns: Detected patterns
            
        Returns:
            List of recommendation strings
        """
        recommendations = []
        
        if df.empty:
            return ["No recommendations available - no data found matching criteria."]
        
        # Generate recommendations based on patterns
        for pattern in patterns:
            if pattern['type'] == 'disparity':
                recommendations.append(
                    f"Consider allocating additional technology funding to schools with high low-income populations "
                    f"to address the identified spending gap."
                )
            elif pattern['type'] == 'performance' and 'class_size' in pattern.get('description', '').lower():
                recommendations.append(
                    "Consider reducing class sizes in underperforming schools, as data shows smaller classes "
                    "correlate with higher graduation rates."
                )
        
        # Use LLM for additional recommendations
        try:
            pattern_summary = "\n".join([p['description'] for p in patterns])
            llm_prompt = f"""Based on this education data analysis:
Query: {query}
Patterns found: {pattern_summary if patterns else 'None'}

Generate 2-3 specific, actionable recommendations for policymakers or school administrators."""
            
            llm_recommendations = self.call_llm(
                [{'role': 'user', 'content': llm_prompt}],
                system_prompt="You are an education policy advisor. Provide concise, actionable recommendations."
            )
            
            # Parse LLM response into list
            llm_recs = [r.strip() for r in llm_recommendations.split('\n') if r.strip() and r.strip()[0].isdigit()]
            recommendations.extend(llm_recs)
        except Exception as e:
            logger.error(f"Error generating LLM recommendations: {e}")
        
        # Ensure we have at least one recommendation
        if not recommendations:
            recommendations.append(
                "Review the identified patterns and consider targeted interventions based on the specific needs "
                "of the schools in question."
            )
        
        return recommendations[:5]  # Limit to 5 recommendations
    
    def _calculate_summary_stats(self, df: pd.DataFrame) -> Dict[str, Any]:
        """Calculate summary statistics for the data.
        
        Args:
            df: DataFrame to analyze
            
        Returns:
            Dictionary with summary statistics
        """
        if df.empty:
            return {}
        
        stats = {
            'total_records': len(df),
            'columns': list(df.columns)
        }
        
        # Add numeric column statistics
        numeric_cols = df.select_dtypes(include=['number']).columns
        for col in numeric_cols:
            stats[f'{col}_mean'] = float(df[col].mean())
            stats[f'{col}_min'] = float(df[col].min())
            stats[f'{col}_max'] = float(df[col].max())
        
        return stats
    
    def _fallback_insights(self, df: pd.DataFrame, query: str) -> str:
        """Generate basic insights without LLM.
        
        Args:
            df: DataFrame with data
            query: Original query
            
        Returns:
            Basic insights string
        """
        if df.empty:
            return "No data found matching the query criteria."
        
        insights = [f"Found {len(df)} schools matching the query criteria."]
        
        if 'county' in df.columns:
            counties = df['county'].unique()
            insights.append(f"Schools span {len(counties)} county/counties: {', '.join(counties[:5])}")
        
        if 'graduation_rate' in df.columns:
            avg_grad = df['graduation_rate'].mean()
            insights.append(f"Average graduation rate: {avg_grad:.1f}%")
        
        if 'per_pupil_funding' in df.columns:
            avg_funding = df['per_pupil_funding'].mean()
            insights.append(f"Average per-pupil funding: ${avg_funding:,.2f}")
        
        return " ".join(insights)
