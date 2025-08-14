"""
Utility functions for the Laravel Codebase Chat Interface.
"""

import os
import json
from pathlib import Path
from typing import Dict, List, Any, Optional
from rich.console import Console
from rich.table import Table

console = Console()

def validate_laravel_project(project_path: Path) -> bool:
    """Validate that the given path is a Laravel project."""
    
    required_files = ['artisan', 'composer.json']
    required_dirs = ['app', 'config', 'routes']
    
    # Check for required files
    for file_name in required_files:
        if not (project_path / file_name).exists():
            console.print(f"[red]Missing required file: {file_name}[/red]")
            return False
    
    # Check for required directories
    for dir_name in required_dirs:
        if not (project_path / dir_name).is_dir():
            console.print(f"[red]Missing required directory: {dir_name}[/red]")
            return False
    
    # Check composer.json for Laravel
    try:
        composer_file = project_path / 'composer.json'
        with open(composer_file, 'r') as f:
            composer_data = json.load(f)
            
        # Check if Laravel is in dependencies
        require = composer_data.get('require', {})
        if 'laravel/framework' not in require:
            console.print("[yellow]Warning: Laravel framework not found in composer.json dependencies[/yellow]")
            # Don't return False, as it might be an older Laravel version or custom setup
    
    except Exception as e:
        console.print(f"[yellow]Warning: Could not read composer.json: {e}[/yellow]")
    
    console.print("[green]✅ Valid Laravel project detected[/green]")
    return True

def format_file_size(size_bytes: int) -> str:
    """Format file size in human readable format."""
    if size_bytes == 0:
        return "0B"
    
    size_names = ["B", "KB", "MB", "GB"]
    i = 0
    while size_bytes >= 1024 and i < len(size_names) - 1:
        size_bytes /= 1024.0
        i += 1
    
    return f"{size_bytes:.1f}{size_names[i]}"

def create_project_summary(files_data: List[Dict]) -> Dict[str, Any]:
    """Create a summary of the scanned Laravel project."""
    summary = {
        'total_files': len(files_data),
        'total_size': 0,
        'file_types': {},
        'components': {
            'controllers': 0,
            'models': 0,
            'migrations': 0,
            'views': 0,
            'routes': 0,
            'configs': 0
        },
        'directories': {},
        'largest_files': [],
        'functions_count': 0,
        'classes_count': 0
    }
    
    for file_data in files_data:
        metadata = file_data['metadata']
        
        # File size
        file_size = metadata.get('file_size', 0)
        summary['total_size'] += file_size
        
        # File types
        file_type = metadata.get('file_type', 'unknown')
        summary['file_types'][file_type] = summary['file_types'].get(file_type, 0) + 1
        
        # Components
        file_path = metadata.get('file_path', '')
        if 'app/Http/Controllers' in file_path:
            summary['components']['controllers'] += 1
        elif 'app/Models' in file_path:
            summary['components']['models'] += 1
        elif 'database/migrations' in file_path:
            summary['components']['migrations'] += 1
        elif 'resources/views' in file_path:
            summary['components']['views'] += 1
        elif 'routes/' in file_path:
            summary['components']['routes'] += 1
        elif 'config/' in file_path:
            summary['components']['configs'] += 1
        
        # Directories
        directory = str(Path(file_path).parent)
        summary['directories'][directory] = summary['directories'].get(directory, 0) + 1
        
        # Largest files
        summary['largest_files'].append({
            'path': file_path,
            'size': file_size,
            'formatted_size': format_file_size(file_size)
        })
        
        # Functions and classes
        summary['functions_count'] += len(metadata.get('functions', []))
        summary['classes_count'] += len(metadata.get('classes', []))
    
    # Sort largest files
    summary['largest_files'].sort(key=lambda x: x['size'], reverse=True)
    summary['largest_files'] = summary['largest_files'][:10]  # Top 10
    
    return summary

def print_project_summary(summary: Dict[str, Any]):
    """Print a formatted project summary."""
    console.print("\n[bold blue]📊 Laravel Project Summary[/bold blue]")
    
    # Basic stats
    table = Table(title="Project Statistics")
    table.add_column("Metric", style="cyan")
    table.add_column("Value", style="green")
    
    table.add_row("Total Files", str(summary['total_files']))
    table.add_row("Total Size", format_file_size(summary['total_size']))
    table.add_row("Total Functions", str(summary['functions_count']))
    table.add_row("Total Classes", str(summary['classes_count']))
    
    console.print(table)
    
    # Components breakdown
    console.print("\n[bold cyan]🏗️ Laravel Components:[/bold cyan]")
    components_table = Table()
    components_table.add_column("Component", style="yellow")
    components_table.add_column("Count", style="green")
    
    for component, count in summary['components'].items():
        if count > 0:
            components_table.add_row(component.title(), str(count))
    
    console.print(components_table)
    
    # File types
    console.print("\n[bold cyan]📄 File Types:[/bold cyan]")
    for file_type, count in sorted(summary['file_types'].items()):
        console.print(f"  {file_type}: {count} files")
    
    # Largest files
    if summary['largest_files']:
        console.print("\n[bold cyan]📈 Largest Files:[/bold cyan]")
        for file_info in summary['largest_files'][:5]:
            console.print(f"  {file_info['formatted_size']} - {file_info['path']}")

def check_dependencies() -> bool:
    """Check if all required dependencies are installed."""
    required_packages = [
        'langchain',
        'langchain-openai',
        'chromadb',
        'openai',
        'python-dotenv',
        'tiktoken',
        'rich',
        'typer',
        'pydantic'
    ]
    
    missing_packages = []
    
    for package in required_packages:
        try:
            __import__(package.replace('-', '_'))
        except ImportError:
            missing_packages.append(package)
    
    if missing_packages:
        console.print("[red]Missing required packages:[/red]")
        for package in missing_packages:
            console.print(f"  - {package}")
        console.print("\n[yellow]Please install missing packages with:[/yellow]")
        console.print(f"pip install {' '.join(missing_packages)}")
        return False
    
    console.print("[green]✅ All required dependencies are installed[/green]")
    return True

def estimate_costs(total_tokens: int, files_count: int) -> Dict[str, float]:
    """Estimate the costs for indexing and using the system."""
    
    # OpenAI pricing (as of 2024)
    embedding_cost_per_1k = 0.0001  # text-embedding-3-small
    gpt4_mini_input_cost_per_1k = 0.00015
    gpt4_mini_output_cost_per_1k = 0.0006
    
    # Embedding cost (one-time)
    embedding_cost = (total_tokens / 1000) * embedding_cost_per_1k
    
    # Estimated query costs (per query)
    avg_context_tokens = 2000  # Average context retrieved per query
    avg_response_tokens = 500  # Average response length
    
    query_input_cost = (avg_context_tokens / 1000) * gpt4_mini_input_cost_per_1k
    query_output_cost = (avg_response_tokens / 1000) * gpt4_mini_output_cost_per_1k
    cost_per_query = query_input_cost + query_output_cost
    
    return {
        'embedding_cost': embedding_cost,
        'cost_per_query': cost_per_query,
        'cost_100_queries': cost_per_query * 100,
        'cost_1000_queries': cost_per_query * 1000
    }

def print_cost_estimate(costs: Dict[str, float]):
    """Print formatted cost estimates."""
    console.print("\n[bold blue]💰 Cost Estimates[/bold blue]")
    
    table = Table()
    table.add_column("Operation", style="cyan")
    table.add_column("Estimated Cost (USD)", style="green")
    
    table.add_row("Initial Indexing", f"${costs['embedding_cost']:.4f}")
    table.add_row("Per Query", f"${costs['cost_per_query']:.4f}")
    table.add_row("100 Queries", f"${costs['cost_100_queries']:.2f}")
    table.add_row("1000 Queries", f"${costs['cost_1000_queries']:.2f}")
    
    console.print(table)
    console.print("\n[yellow]Note: Costs are estimates based on current OpenAI pricing[/yellow]")

def save_project_metadata(project_path: Path, summary: Dict, output_dir: Path):
    """Save project metadata to a JSON file."""
    metadata = {
        'project_path': str(project_path),
        'scan_timestamp': str(Path().cwd()),
        'summary': summary
    }
    
    metadata_file = output_dir / 'project_metadata.json'
    with open(metadata_file, 'w') as f:
        json.dump(metadata, f, indent=2)
    
    console.print(f"[green]Project metadata saved to: {metadata_file}[/green]")

def load_project_metadata(output_dir: Path) -> Optional[Dict]:
    """Load project metadata from JSON file."""
    metadata_file = output_dir / 'project_metadata.json'
    
    if not metadata_file.exists():
        return None
    
    try:
        with open(metadata_file, 'r') as f:
            return json.load(f)
    except Exception as e:
        console.print(f"[yellow]Warning: Could not load project metadata: {e}[/yellow]")
        return None 