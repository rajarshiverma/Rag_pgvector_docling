import argparse
import sys
import os
from rich.console import Console
from rich.panel import Panel
from rich.markdown import Markdown
from rich.table import Table
from rich.live import Live
import concurrent.futures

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
    
    try:
        llm_client = LLMClient()
        
        # 1. Decompose Query
        with console.status("[bold yellow]🤔 Decomposing query...[/bold yellow]"):
            sub_queries = llm_client.decompose_query(query)
        
        if len(sub_queries) > 1:
            console.print(f"[dim]Decomposed into {len(sub_queries)} sub-queries: {sub_queries}[/dim]")
        
        # 2. Concurrent Retrieval
        all_chunks = []
        seen_chunk_ids = set()
        
        with console.status("[bold yellow]🔍 Retrieving context concurrently...[/bold yellow]"):
            with concurrent.futures.ThreadPoolExecutor() as executor:
                # Map sub-queries to retrieval function
                future_to_query = {executor.submit(retrieve_similar_chunks, sq): sq for sq in sub_queries}
                
                for future in concurrent.futures.as_completed(future_to_query):
                    sq = future_to_query[future]
                    try:
                        chunks = future.result()
                        for chunk in chunks:
                            # Deduplicate based on content (simple hash)
                            chunk_hash = hash(chunk['content'])
                            if chunk_hash not in seen_chunk_ids:
                                seen_chunk_ids.add(chunk_hash)
                                all_chunks.append(chunk)
                    except Exception as e:
                        console.print(f"[red]Error retrieving for '{sq}': {e}[/red]")
        
        if not all_chunks:
            console.print("[red]❌ No relevant context found.[/red]")
            return

        # 3. Display Sources
        table = Table(title="📚 Retrieved Sources (Combined)", show_header=True, header_style="bold magenta")
        table.add_column("Score", style="dim", width=10)
        table.add_column("Source", style="cyan")
        table.add_column("Content Preview")
        
        # Sort by score (descending) if available
        all_chunks.sort(key=lambda x: x.get('score', 0), reverse=True)
        
        for c in all_chunks[:5]: # Show top 5 unique
            preview = c['content'][:100].replace('\n', ' ') + "..."
            source = c['metadata'].get('source', 'Unknown')
            score = f"{c.get('score', 0):.4f}"
            table.add_row(score, source, preview)
        
        console.print(table)
        
        # 4. Generate Answer
        console.print("\n[bold green]🤖 AI Answer:[/bold green]")
        
        response_generator = llm_client.generate_answer(query, all_chunks)
        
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
