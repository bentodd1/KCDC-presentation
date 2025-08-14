#!/usr/bin/env python3
"""
Laravel Codebase Chat Interface
A chat interface for talking to your Laravel codebase using ChromaDB, LangChain, and OpenAI API.
"""

import os
import sys
from pathlib import Path
from typing import List, Dict, Any
from dotenv import load_dotenv
import typer
from rich.console import Console
from rich.prompt import Prompt
from rich.panel import Panel
from rich.markdown import Markdown

from code_scanner import LaravelCodeScanner
from document_processor import DocumentProcessor
from chat_interface import ChatInterface

# Load environment variables
load_dotenv()

console = Console()
app = typer.Typer()

class LaravelCodebaseChat:
    """Main application class for the Laravel codebase chat interface."""
    
    def __init__(self, laravel_project_path: str):
        self.laravel_project_path = Path(laravel_project_path)
        self.scanner = LaravelCodeScanner(self.laravel_project_path)
        self.processor = DocumentProcessor()
        self.chat = ChatInterface()
        self.is_indexed = False
    
    def validate_environment(self) -> bool:
        """Validate that all required environment variables are set."""
        api_key = os.getenv("OPENAI_API_KEY")
        if not api_key:
            console.print("[red]Error: OPENAI_API_KEY environment variable not set![/red]")
            return False
        
        if not self.laravel_project_path.exists():
            console.print(f"[red]Error: Laravel project path does not exist: {self.laravel_project_path}[/red]")
            return False
            
        return True
    
    def index_codebase(self) -> bool:
        """Scan and index the Laravel codebase."""
        try:
            console.print("\n[yellow]🔍 Scanning Laravel codebase...[/yellow]")
            
            # Scan the codebase
            files = self.scanner.scan_project()
            if not files:
                console.print("[red]No files found to index![/red]")
                return False
            
            console.print(f"[green]Found {len(files)} files to process[/green]")
            
            # Process and index files
            console.print("\n[yellow]📚 Processing and indexing files...[/yellow]")
            success = self.processor.process_and_index_files(files)
            
            if success:
                console.print("[green]✅ Codebase indexing completed successfully![/green]")
                self.is_indexed = True
                return True
            else:
                console.print("[red]❌ Failed to index codebase![/red]")
                return False
                
        except Exception as e:
            console.print(f"[red]Error during indexing: {str(e)}[/red]")
            return False
    
    def start_chat(self):
        """Start the interactive chat interface."""
        if not self.is_indexed:
            console.print("[yellow]Codebase not indexed yet. Indexing now...[/yellow]")
            if not self.index_codebase():
                return
        
        console.print("\n" + "="*60)
        console.print(Panel.fit(
            "[bold blue]Laravel Codebase Chat Interface[/bold blue]\n"
            "Ask questions about your Laravel codebase!\n"
            "Type 'exit', 'quit', or 'q' to exit.",
            border_style="blue"
        ))
        console.print("="*60 + "\n")
        
        while True:
            try:
                # Get user input
                user_input = Prompt.ask("\n[bold cyan]You[/bold cyan]")
                
                if user_input.lower() in ['exit', 'quit', 'q']:
                    console.print("\n[yellow]Goodbye! 👋[/yellow]")
                    break
                
                if not user_input.strip():
                    continue
                
                # Get response from chat interface
                console.print("\n[yellow]🤔 Thinking...[/yellow]")
                response = self.chat.get_response(user_input, self.processor.vectorstore)
                
                # Display response
                console.print(f"\n[bold green]Assistant[/bold green]:")
                console.print(Panel(Markdown(response), border_style="green"))
                
            except KeyboardInterrupt:
                console.print("\n\n[yellow]Goodbye! 👋[/yellow]")
                break
            except Exception as e:
                console.print(f"\n[red]Error: {str(e)}[/red]")

@app.command()
def main(
    laravel_path: str = typer.Argument(
        "/Users/bentodd/PhpstormProjects/odds-tracker",
        help="Path to the Laravel project to analyze"
    ),
    reindex: bool = typer.Option(
        False, 
        "--reindex", 
        help="Force reindexing of the codebase"
    )
):
    """Laravel Codebase Chat Interface - Chat with your Laravel codebase using AI."""
    
    # Initialize the chat application
    chat_app = LaravelCodebaseChat(laravel_path)
    
    # Validate environment
    if not chat_app.validate_environment():
        raise typer.Exit(1)
    
    console.print(Panel.fit(
        f"[bold blue]Laravel Codebase Chat[/bold blue]\n"
        f"Project: {laravel_path}\n"
        f"Powered by OpenAI + ChromaDB + LangChain",
        border_style="blue"
    ))
    
    # Check if we need to reindex or if this is the first run
    if reindex or not Path("chroma_db").exists():
        if not chat_app.index_codebase():
            raise typer.Exit(1)
    else:
        # Load existing vector store
        console.print("[yellow]Loading existing index...[/yellow]")
        chat_app.processor.load_existing_vectorstore()
        chat_app.is_indexed = True
        console.print("[green]✅ Existing index loaded![/green]")
    
    # Start the chat interface
    chat_app.start_chat()

if __name__ == "__main__":
    app() 