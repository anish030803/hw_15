import argparse
import os
import sys
from datetime import datetime
from rich.console import Console
from rich.table import Table
from rich.progress import Progress, SpinnerColumn, TextColumn, BarColumn, TaskProgressColumn
from rich.panel import Panel
from rich.markdown import Markdown

from fetchers import fetch_arxiv_papers, fetch_biorxiv_papers
from analyzer import analyze_papers, rank_papers

console = Console()

def load_foundational_dois(path):
    if not os.path.exists(path):
        console.print(f"[bold red]Error:[/bold red] File not found at {path}")
        return []
    with open(path, 'r') as f:
        return [line.strip() for line in f if line.strip() and not line.startswith('#')]

def save_results_to_file(ranked_papers, topic, days, foundational_dois):
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    filename = f"results_{timestamp}.md"
    
    with open(filename, 'w') as f:
        f.write(f"# Paper Relevance Report\n\n")
        f.write(f"**Topic:** {topic}\n")
        f.write(f"**Date Range:** Last {days} days\n")
        f.write(f"**Foundational DOIs:** {len(foundational_dois)} checked\n")
        f.write(f"**Generated:** {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n\n")
        
        f.write("## Ranked Papers\n\n")
        
        for i, paper in enumerate(ranked_papers, 1):
            priority = "Low"
            if paper['citation_count'] > 0:
                priority = "Medium"
            if paper['citation_count'] > len(foundational_dois) * 0.5:
                priority = "High"
            
            f.write(f"### {i}. [{priority}] {paper['title']}\n")
            f.write(f"- **Source:** {paper['source']}\n")
            f.write(f"- **Published:** {paper['published']}\n")
            f.write(f"- **Foundational Citations:** {paper['citation_count']}/{len(foundational_dois)}\n")
            if paper['citation_count'] > 0:
                f.write(f"- **Matches:** {', '.join(paper['cited_foundational'])}\n")
            f.write(f"- **DOI:** {paper.get('doi', 'N/A')}\n")
            f.write(f"- **PDF:** {paper['pdf_url']}\n")
            f.write(f"- **Summary:** {paper['summary'][:200]}...\n\n")
            
    return filename

def main():
    console.print(Panel.fit("[bold blue]Paper Relevance Tracker (DOI Edition)[/bold blue]", border_style="blue"))
    
    # Interactive Input Flow
    topic = console.input("[bold green]Enter topic to search[/bold green] (e.g., 'AI framework'): ").strip()
    while not topic:
        topic = console.input("[bold red]Topic cannot be empty.[/bold red] Enter topic: ").strip()
        
    days_str = console.input("[bold green]How many days back to search?[/bold green] (e.g., 7): ").strip()
    try:
        days = int(days_str)
    except ValueError:
        console.print("[yellow]Invalid number. Defaulting to 7 days.[/yellow]")
        days = 7
        
    foundational_path = "foundational_dois.txt"
    user_path = console.input(f"[bold green]Enter path to foundational DOIs list[/bold green] [default: {foundational_path}]: ").strip()
    if user_path:
        foundational_path = user_path
        
    foundational_dois = load_foundational_dois(foundational_path)
    if not foundational_dois:
        console.print("[bold red]No foundational DOIs loaded. Exiting.[/bold red]")
        return

    console.print(f"\n[cyan]Searching for '{topic}' papers from the last {days} days...[/cyan]")
    console.print(f"[cyan]Comparing against {len(foundational_dois)} foundational DOIs.[/cyan]")
    
    # Fetch
    with console.status("[bold green]Fetching papers from arXiv and bioRxiv...[/bold green]", spinner="dots"):
        arxiv_papers = fetch_arxiv_papers(topic, days)
        biorxiv_papers = fetch_biorxiv_papers(topic, days)
        all_papers = arxiv_papers + biorxiv_papers
    
    if not all_papers:
        console.print("[bold red]No new papers found in the specified interval.[/bold red]")
        return
        
    console.print(f"[green]Found {len(all_papers)} papers. Starting analysis...[/green]")
    
    # Analyze with Progress Bar
    analyzed_papers = []
    
    with Progress(
        SpinnerColumn(),
        TextColumn("[progress.description]{task.description}"),
        BarColumn(),
        TaskProgressColumn(),
        console=console
    ) as progress:
        task = progress.add_task("[cyan]Analyzing papers...", total=len(all_papers))
        
        # We need to modify analyze_papers to yield progress or just inline the loop here
        # For simplicity, we'll inline the loop logic from analyzer.py here or wrap it
        # Let's inline the loop to update progress bar properly
        
        from pdf_processor import download_pdf, extract_text_from_pdf, scrape_citations_from_web, find_doi_citations
        
        for paper in all_papers:
            progress.update(task, description=f"[cyan]Processing: {paper['title'][:30]}...")
            
            text = ""
            pdf_path = download_pdf(paper['pdf_url'])
            
            if pdf_path:
                text = extract_text_from_pdf(pdf_path)
                try:
                    os.remove(pdf_path)
                except:
                    pass
            
            if not text or len(text) < 100:
                text = scrape_citations_from_web(paper['pdf_url'])
                
            if text:
                count, matches = find_doi_citations(text, foundational_dois)
                paper['citation_count'] = count
                paper['cited_foundational'] = matches
            else:
                paper['citation_count'] = 0
                paper['cited_foundational'] = []
                
            analyzed_papers.append(paper)
            progress.advance(task)

    # Rank
    ranked_papers = rank_papers(analyzed_papers)
    
    # Display Table
    table = Table(title="Ranked Papers", show_header=True, header_style="bold magenta")
    table.add_column("Rank", style="dim", width=4)
    table.add_column("Priority", width=10)
    table.add_column("Title", style="bold")
    table.add_column("Citations", justify="center")
    table.add_column("Source")
    
    for i, paper in enumerate(ranked_papers[:20], 1): # Show top 20 in terminal
        priority = "[red]Low[/red]"
        if paper['citation_count'] > 0:
            priority = "[yellow]Medium[/yellow]"
        if paper['citation_count'] > len(foundational_dois) * 0.5:
            priority = "[green]High[/green]"
            
        table.add_row(
            str(i), 
            priority, 
            paper['title'], 
            f"{paper['citation_count']}/{len(foundational_dois)}",
            paper['source']
        )
        
    console.print(table)
    
    if len(ranked_papers) > 20:
        console.print(f"[dim]... and {len(ranked_papers) - 20} more papers.[/dim]")

    # Save Results
    filename = save_results_to_file(ranked_papers, topic, days, foundational_dois)
    console.print(f"\n[bold green]Results saved to {filename}[/bold green]")
        
if __name__ == "__main__":
    main()
