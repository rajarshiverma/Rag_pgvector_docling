import argparse
import sys
import os
from rich.console import Console
from rich.panel import Panel
from rich.markdown import Markdown
from rich.table import Table
from rich.live import Live

# Add src to path
sys.path.append(os.getcwd())

from src.ingestion.orchestrator import ingest_directory
from src.retriever.query import retrieve_similar_chunks
from src.llm.llm_client import LLMClient
from src.db.connection import get_cursor

console = Console()

def handle_ingest(args):
    console.print(f"[bold blue]📂 Starting ingestion for:[/bold blue] {args.dir}")
    ingest_directory(args.dir)
    console.print("[bold green]✨ Ingestion complete![/bold green]")

def handle_query(args):
    query = args.query
    console.print(f"\n[bold cyan]❓ Question:[/bold cyan] {query}")
    
    # 1. Retrieve
    with console.status("[bold yellow]🔍 Retrieving context...[/bold yellow]"):
        chunks = retrieve_similar_chunks(query, limit=5)
    
    if not chunks:
        console.print("[red]❌ No relevant context found.[/red]")
        return

    # Display Sources
    table = Table(title="📚 Retrieved Sources", show_header=True, header_style="bold magenta")
    table.add_column("Score", style="dim", width=10)
    table.add_column("Source", style="cyan")
    table.add_column("Content Preview")
    
    for c in chunks:
        preview = c['content'][:100].replace('\n', ' ') + "..."
        source = c['metadata'].get('source', 'Unknown')
        score = f"{c['score']:.4f}"
        table.add_row(score, source, preview)
    
    console.print(table)
    
    # 2. Generate Answer
    console.print("\n[bold green]🤖 AI Answer:[/bold green]")
    
    try:
        client = LLMClient()
        response_generator = client.generate_answer(query, chunks)
        
        full_response = ""
        with Live(Markdown(""), refresh_per_second=10) as live:
            for chunk in response_generator:
                full_response += chunk
                live.update(Markdown(full_response))
                
    except Exception as e:
        console.print(f"[bold red]❌ Error generating answer:[/bold red] {e}")

def handle_reset(args):
    if input("⚠️  Are you sure you want to delete all data? (y/n): ").lower() != 'y':
        console.print("[yellow]Cancelled.[/yellow]")
        return
        
    with get_cursor(commit=True) as cur:
        cur.execute("TRUNCATE TABLE documents CASCADE;")
    console.print("[bold red]🗑️  Database reset complete.[/bold red]")

def main():
    parser = argparse.ArgumentParser(description="RAG CLI")
    subparsers = parser.add_subparsers(dest="command", required=True)
    
    # Ingest
    ingest_parser = subparsers.add_parser("ingest", help="Ingest documents from a directory")
    ingest_parser.add_argument("--dir", required=True, help="Directory containing PDF/DOCX files")
    
    # Query
    query_parser = subparsers.add_parser("query", help="Ask a question")
    query_parser.add_argument("query", help="The question to ask")
    
    # Reset
    subparsers.add_parser("reset", help="Clear the database")
    
    args = parser.parse_args()
    
    if args.command == "ingest":
        handle_ingest(args)
    elif args.command == "query":
        handle_query(args)
    elif args.command == "reset":
        handle_reset(args)

if __name__ == "__main__":
    main()
