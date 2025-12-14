"""Agent orchestrator for managing agent lifecycle and A2A communication."""

import asyncio
from typing import Dict, Any, Optional, List
from agents.root_agent import RootAgent
from agents.data_agent import DataAgent
from agents.insights_agent import InsightsAgent
from database.database import EducationDatabase
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class AgentOrchestrator:
    """Manages agent lifecycle and agent-to-agent communication."""
    
    def __init__(self, database: EducationDatabase):
        """Initialize orchestrator with database connection.
        
        Args:
            database: EducationDatabase instance
        """
        self.database = database
        self.agents: Dict[str, Any] = {}
        self.tasks: List[asyncio.Task] = []
        self._initialized = False
    
    async def initialize(self) -> None:
        """Initialize all agents and start their message loops."""
        if self._initialized:
            return
        
        logger.info("Initializing agents...")
        
        # Create agents
        insights_agent = InsightsAgent()
        data_agent = DataAgent(self.database)
        root_agent = RootAgent(data_agent, insights_agent)
        
        # Store agents
        self.agents = {
            'root': root_agent,
            'data': data_agent,
            'insights': insights_agent
        }
        
        # Start agent loops (they will wait for messages)
        # Note: In a production system, these would run in separate tasks
        # For this implementation, we'll use direct message passing
        
        self._initialized = True
        logger.info("All agents initialized")
    
    async def process_query(self, user_query: str) -> Dict[str, Any]:
        """Process a user query through the agent system.
        
        Args:
            user_query: Natural language query from user
            
        Returns:
            Response dictionary with data and insights
        """
        if not self._initialized:
            await self.initialize()
        
        root_agent = self.agents['root']
        
        # Send query to root agent
        response = await root_agent.process_message({
            'query': user_query,
            'type': 'user_query'
        })
        
        return response.get('content', {})
    
    async def shutdown(self) -> None:
        """Shutdown all agents gracefully."""
        logger.info("Shutting down agents...")
        
        # Send shutdown messages to all agents
        shutdown_message = {'type': 'shutdown'}
        
        for agent_name, agent in self.agents.items():
            try:
                await agent.send_message(shutdown_message)
            except Exception as e:
                logger.error(f"Error shutting down {agent_name}: {e}")
        
        # Cancel any running tasks
        for task in self.tasks:
            if not task.done():
                task.cancel()
        
        # Wait for tasks to complete
        if self.tasks:
            await asyncio.gather(*self.tasks, return_exceptions=True)
        
        logger.info("All agents shut down")
    
    def get_agent(self, agent_name: str) -> Optional[Any]:
        """Get agent by name.
        
        Args:
            agent_name: Name of the agent ('root', 'data', or 'insights')
            
        Returns:
            Agent instance or None if not found
        """
        return self.agents.get(agent_name)
    
    async def __aenter__(self):
        """Async context manager entry."""
        await self.initialize()
        return self
    
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        """Async context manager exit."""
        await self.shutdown()
