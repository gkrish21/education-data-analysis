"""Main CLI application for Education Insights Agent System."""

import asyncio
import sys
import logging
from pathlib import Path
from rich.console import Console
from rich.panel import Panel
from rich.table import Table
from rich.prompt import Prompt
from rich.markdown import Markdown

from orchestrator import AgentOrchestrator
from database.database import EducationDatabase
from utils.data_fetcher import DataFetcher

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

console = Console()


def print_welcome():
    """Print welcome message."""
    welcome_text = """
# Education Insights & Resource Recommender

Welcome! This system helps you query education data to identify needs, 
compare resources, and prioritize interventions.

**Example Queries:**
- "Find the five schools in the county with the highest rate of low-income students and the lowest per-pupil technology spending"
- "Find schools with high graduation rates despite below-average funding"
- "Find schools with strong STEM programs and low class sizes"

Type 'exit' or 'quit' to leave.
"""
    console.print(Panel(Markdown(welcome_text), title="Education Agent System", border_style="blue"))


def display_results(response: dict):
    """Display query results in a formatted way.
    
    Args:
        response: Response dictionary from orchestrator
    """
    if not response:
        console.print("[red]No response received[/red]")
        return
    
    # Display main response
    if response.get('response'):
        console.print("\n[bold cyan]Response:[/bold cyan]")
        console.print(Panel(response['response'], border_style="green"))
    
    # Display data in table if available
    data = response.get('data', [])
    if data and len(data) > 0:
        console.print(f"\n[bold cyan]Data ({len(data)} records):[/bold cyan]")
        
        # Create table
        table = Table(show_header=True, header_style="bold magenta")
        
        # Add columns based on first record
        if data:
            columns = list(data[0].keys())
            # Limit columns for display
            display_columns = columns[:8]  # Show first 8 columns
            
            for col in display_columns:
                table.add_column(col, overflow="fold")
            
            # Add rows
            for record in data[:20]:  # Show first 20 records
                row_values = [str(record.get(col, ''))[:50] for col in display_columns]
                table.add_row(*row_values)
            
            if len(data) > 20:
                table.add_row(*["..."] * len(display_columns))
                console.print(f"[dim](Showing first 20 of {len(data)} records)[/dim]")
        
        console.print(table)
    
    # Display insights details
    insights = response.get('insights', {})
    if insights:
        patterns = insights.get('patterns', [])
        recommendations = insights.get('recommendations', [])
        
        if patterns:
            console.print("\n[bold yellow]Patterns:[/bold yellow]")
            for pattern in patterns:
                console.print(f"  • {pattern.get('description', 'N/A')}")
        
        if recommendations:
            console.print("\n[bold yellow]Recommendations:[/bold yellow]")
            for i, rec in enumerate(recommendations, 1):
                console.print(f"  {i}. {rec}")


async def initialize_system():
    """Initialize the agent system and database.
    
    Returns:
        Tuple of (orchestrator, database) instances
    """
    console.print("[yellow]Initializing system...[/yellow]")
    
    # Check if data exists, if not, fetch it
    data_dir = Path("data")
    if not data_dir.exists() or not list(data_dir.glob("*.csv")):
        console.print("[yellow]No data found. Creating sample data...[/yellow]")
        fetcher = DataFetcher(data_dir=str(data_dir))
        fetcher.fetch_sample_data()
        console.print("[green]Sample data created![/green]")
    
    # Initialize database
    console.print("[yellow]Setting up database...[/yellow]")
    database = EducationDatabase()
    
    # Check if database file exists and has data
    db_file = Path("education_data.duckdb")
    if db_file.exists():
        # Try to load existing data first
        try:
            # Check if tables exist
            tables = database.get_available_tables()
            if len(tables) >= 3:
                logger.info("Database already initialized with tables")
            else:
                database.initialize_schema()
                database.load_data_from_csv(force_reload=True)
        except Exception:
            # If there's an issue, reinitialize
            database.initialize_schema()
            database.load_data_from_csv(force_reload=True)
    else:
        # New database - initialize schema and load data
        database.initialize_schema()
        database.load_data_from_csv(force_reload=True)
    
    console.print("[green]Database ready![/green]")
    
    # Initialize orchestrator
    console.print("[yellow]Initializing agents...[/yellow]")
    orchestrator = AgentOrchestrator(database)
    await orchestrator.initialize()
    console.print("[green]System ready![/green]\n")
    
    return orchestrator, database


async def main_loop(orchestrator: AgentOrchestrator):
    """Main interactive loop.
    
    Args:
        orchestrator: AgentOrchestrator instance
    """
    while True:
        try:
            # Get user input
            query = Prompt.ask("\n[bold blue]Your query[/bold blue]")
            
            if query.lower() in ['exit', 'quit', 'q']:
                console.print("[yellow]Goodbye![/yellow]")
                break
            
            if not query.strip():
                continue
            
            # Process query
            console.print("[dim]Processing query...[/dim]")
            try:
                response = await orchestrator.process_query(query)
                # Display results
                display_results(response)
            except Exception as e:
                console.print(f"[red]Error processing query: {str(e)}[/red]")
                console.print_exception()
            
        except KeyboardInterrupt:
            console.print("\n[yellow]Interrupted. Type 'exit' to quit.[/yellow]")
        except Exception as e:
            console.print(f"[red]Error: {str(e)}[/red]")
            console.print_exception()


async def main():
    """Main entry point."""
    print_welcome()
    
    try:
        orchestrator, database = await initialize_system()
        
        async with orchestrator:
            await main_loop(orchestrator)
        
        database.close()
        
    except Exception as e:
        console.print(f"[red]Fatal error: {str(e)}[/red]")
        console.print_exception()
        sys.exit(1)


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        console.print("\n[yellow]Exiting...[/yellow]")
        sys.exit(0)
