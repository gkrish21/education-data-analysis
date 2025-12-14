"""Root Agent for orchestrating the education insights system."""

from typing import Dict, Any, Optional, List
from .base_agent import BaseAgent
from .data_agent import DataAgent
from .insights_agent import InsightsAgent
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class RootAgent(BaseAgent):
    """Root agent that coordinates all other agents."""
    
    def __init__(self, data_agent: DataAgent, insights_agent: InsightsAgent, llm_model: Optional[str] = None):
        """Initialize Root Agent.
        
        Args:
            data_agent: DataAgent instance
            insights_agent: InsightsAgent instance
            llm_model: Optional LLM model name
        """
        super().__init__("RootAgent", llm_model)
        self.data_agent = data_agent
        self.insights_agent = insights_agent
        self.conversation_history: List[Dict[str, str]] = []
    
    async def handle_message(self, message: Dict[str, Any]) -> Any:
        """Handle user queries and coordinate agent workflow.
        
        Args:
            message: Message dictionary with 'query' field containing user query
            
        Returns:
            Complete response with data and insights
        """
        user_query = message.get('query', '')
        logger.info(f"RootAgent received query: {user_query}")
        
        # Add to conversation history
        self.conversation_history.append({'role': 'user', 'content': user_query})
        
        # Determine if this is a greeting or a data query
        if self._is_greeting(user_query):
            response = self._generate_greeting()
            self.conversation_history.append({'role': 'assistant', 'content': response})
            return {
                'response': response,
                'data': None,
                'insights': None
            }
        
        # Route to Data Agent first
        try:
            data_response = await self.data_agent.process_message({
                'query': user_query,
                'type': 'data_query'
            })
        except Exception as e:
            logger.error(f"Error calling DataAgent: {e}", exc_info=True)
            return {
                'response': f"I encountered an error processing your query: {str(e)}",
                'data': None,
                'insights': None,
                'error': str(e)
            }
        
        if data_response.get('status') == 'error' or not data_response.get('content', {}).get('data'):
            error_msg = data_response.get('content', {}).get('error', 'Unknown error')
            return {
                'response': f"I couldn't retrieve the data you requested. {error_msg}",
                'data': None,
                'insights': None,
                'error': error_msg
            }
        
        data_content = data_response.get('content', {})
        
        # Route to Insights Agent
        insights_message = {
            'data': data_content.get('data', []),
            'original_query': user_query,
            'sql': data_content.get('sql', ''),
            'type': 'insights_request'
        }
        
        insights_response = await self.insights_agent.process_message(insights_message)
        insights_content = insights_response.get('content', {})
        
        # Format final response
        final_response = self._format_response(
            user_query,
            data_content,
            insights_content
        )
        
        self.conversation_history.append({'role': 'assistant', 'content': final_response})
        
        return {
            'response': final_response,
            'data': data_content.get('data', []),
            'insights': insights_content,
            'sql': data_content.get('sql'),
            'row_count': data_content.get('row_count', 0)
        }
    
    def _is_greeting(self, query: str) -> bool:
        """Check if query is a greeting.
        
        Args:
            query: User query string
            
        Returns:
            True if query appears to be a greeting
        """
        greeting_keywords = ['hello', 'hi', 'hey', 'greetings', 'help', 'what can you do']
        query_lower = query.lower().strip()
        query_words = set(query_lower.split())
        
        # Check if any greeting keyword appears as a whole word (not substring)
        has_greeting = any(keyword in query_words for keyword in greeting_keywords)
        
        # Also check for very short queries that might be greetings
        is_short = len(query.split()) < 3
        
        return has_greeting and len(query.split()) < 10
    
    def _generate_greeting(self) -> str:
        """Generate greeting message.
        
        Returns:
            Greeting string
        """
        return """Hello! I'm an Education Insights Assistant. I can help you:

• Find schools based on demographics, funding, or performance metrics
• Compare resource allocation across schools and districts
• Identify schools with specific characteristics (e.g., high low-income rates, low tech spending)
• Analyze patterns and generate recommendations

Try asking me:
- "Find the five schools in the county with the highest rate of low-income students and the lowest per-pupil technology spending"
- "Find schools with high graduation rates despite below-average funding"
- "Find schools with strong STEM programs and low class sizes"

What would you like to know?"""
    
    def _format_response(self, query: str, data_content: Dict, insights_content: Dict) -> str:
        """Format final response combining data and insights.
        
        Args:
            query: Original user query
            data_content: Response from Data Agent
            insights_content: Response from Insights Agent
            
        Returns:
            Formatted response string
        """
        response_parts = []
        
        # Add insights summary
        if insights_content.get('insights'):
            response_parts.append("## Analysis")
            response_parts.append(insights_content['insights'])
            response_parts.append("")
        
        # Add patterns if found
        patterns = insights_content.get('patterns', [])
        if patterns:
            response_parts.append("## Key Patterns Identified")
            for pattern in patterns:
                response_parts.append(f"• {pattern.get('description', 'N/A')}")
            response_parts.append("")
        
        # Add recommendations
        recommendations = insights_content.get('recommendations', [])
        if recommendations:
            response_parts.append("## Recommendations")
            for i, rec in enumerate(recommendations, 1):
                response_parts.append(f"{i}. {rec}")
            response_parts.append("")
        
        # Add data summary
        row_count = data_content.get('row_count', 0)
        if row_count > 0:
            response_parts.append(f"## Results")
            response_parts.append(f"Found {row_count} school(s) matching your criteria.")
            
            # Show sample data if available
            data = data_content.get('data', [])
            if data and len(data) <= 5:
                response_parts.append("\nSchools found:")
                for school in data:
                    if 'school_name' in school:
                        response_parts.append(f"  • {school.get('school_name', 'N/A')}")
                    elif 'school_id' in school:
                        response_parts.append(f"  • {school.get('school_id', 'N/A')}")
        
        return "\n".join(response_parts)
    
    def get_conversation_history(self) -> List[Dict[str, str]]:
        """Get conversation history.
        
        Returns:
            List of conversation messages
        """
        return self.conversation_history.copy()
