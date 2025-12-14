"""Base agent class for all agents in the system."""

from abc import ABC, abstractmethod
from typing import Dict, Any, Optional, List
import asyncio
from langchain_openai import ChatOpenAI
from langchain_core.messages import HumanMessage, AIMessage, SystemMessage
import logging
import os
from dotenv import load_dotenv

load_dotenv()

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class BaseAgent(ABC):
    """Abstract base class for all agents."""
    
    def __init__(self, name: str, llm_model: Optional[str] = None):
        """Initialize base agent.
        
        Args:
            name: Agent name/identifier
            llm_model: LLM model name (defaults to gpt-3.5-turbo)
        """
        self.name = name
        self.llm_model = llm_model or os.getenv("LLM_MODEL", "gpt-3.5-turbo")
        
        # Initialize LLM
        api_key = os.getenv("OPENAI_API_KEY")
        if not api_key:
            logger.warning("OPENAI_API_KEY not found in environment. LLM features may not work.")
        
        self.llm = ChatOpenAI(
            model=self.llm_model,
            temperature=0.3,
            api_key=api_key
        ) if api_key else None
        
        self.message_queue = asyncio.Queue()
        self.response_queue = asyncio.Queue()
        logger.info(f"Initialized agent: {name}")
    
    async def send_message(self, message: Dict[str, Any], target_agent: Optional['BaseAgent'] = None) -> None:
        """Send message to another agent or queue.
        
        Args:
            message: Message dictionary with 'content' and optional metadata
            target_agent: Target agent to send message to (if None, uses queue)
        """
        if target_agent:
            await target_agent.receive_message(message)
        else:
            await self.message_queue.put(message)
    
    async def receive_message(self, message: Dict[str, Any]) -> None:
        """Receive message from another agent.
        
        Args:
            message: Message dictionary
        """
        await self.message_queue.put(message)
    
    async def process_message(self, message: Dict[str, Any]) -> Dict[str, Any]:
        """Process incoming message and generate response.
        
        Args:
            message: Incoming message dictionary
            
        Returns:
            Response message dictionary
        """
        try:
            response = await self.handle_message(message)
            return {
                'from_agent': self.name,
                'content': response,
                'status': 'success'
            }
        except Exception as e:
            logger.error(f"Error processing message in {self.name}: {e}")
            return {
                'from_agent': self.name,
                'content': f"Error: {str(e)}",
                'status': 'error'
            }
    
    @abstractmethod
    async def handle_message(self, message: Dict[str, Any]) -> Any:
        """Handle incoming message - must be implemented by subclasses.
        
        Args:
            message: Incoming message dictionary
            
        Returns:
            Response content
        """
        pass
    
    def call_llm(self, messages: List[Dict[str, str]], system_prompt: Optional[str] = None) -> str:
        """Call LLM with messages.
        
        Args:
            messages: List of message dictionaries with 'role' and 'content'
            system_prompt: Optional system prompt
            
        Returns:
            LLM response text
        """
        if not self.llm:
            raise ValueError("LLM not initialized. Please set OPENAI_API_KEY environment variable.")
        
        langchain_messages = []
        
        if system_prompt:
            langchain_messages.append(SystemMessage(content=system_prompt))
        
        for msg in messages:
            role = msg.get('role', 'user')
            content = msg.get('content', '')
            
            if role == 'user':
                langchain_messages.append(HumanMessage(content=content))
            elif role == 'assistant':
                langchain_messages.append(AIMessage(content=content))
        
        try:
            response = self.llm.invoke(langchain_messages)
            return response.content
        except Exception as e:
            logger.error(f"LLM call error: {e}")
            raise
    
    async def run(self) -> None:
        """Main agent loop - processes messages from queue."""
        logger.info(f"Agent {self.name} started")
        
        while True:
            try:
                message = await self.message_queue.get()
                
                if message.get('type') == 'shutdown':
                    logger.info(f"Agent {self.name} shutting down")
                    break
                
                response = await self.process_message(message)
                await self.response_queue.put(response)
                
            except asyncio.CancelledError:
                logger.info(f"Agent {self.name} cancelled")
                break
            except Exception as e:
                logger.error(f"Error in agent {self.name} loop: {e}")
