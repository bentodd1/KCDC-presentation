"""
Laravel Code Scanner
Intelligently scans Laravel project structure and filters relevant files for indexing.
"""

import os
import re
from pathlib import Path
from typing import List, Dict, Set
from rich.console import Console

console = Console()

class LaravelCodeScanner:
    """Scanner for Laravel project files with intelligent filtering."""
    
    def __init__(self, project_path: Path):
        self.project_path = Path(project_path)
        self.max_file_size = 100 * 1024  # 100KB limit
        
        # File patterns to include
        self.include_patterns = {
            '*.php',
            '*.blade.php',
            '*.json',
            '*.env.example',
            '*.md',
            '*.yaml',
            '*.yml'
        }
        
        # Directories to include (relative to project root)
        self.include_dirs = {
            'app',
            'routes',
            'database/migrations',
            'database/seeders',
            'database/factories',
            'config',
            'resources/views',
            'resources/lang',
            'tests/Feature',
            'tests/Unit'
        }
        
        # Directories to exclude
        self.exclude_dirs = {
            'vendor',
            'node_modules',
            '.git',
            'storage/app',
            'storage/framework',
            'storage/logs',
            'bootstrap/cache',
            'public/build',
            'public/hot',
            '.idea',
            '.vscode',
            'coverage'
        }
        
        # File patterns to exclude
        self.exclude_patterns = {
            '*.log',
            '*.cache',
            '*.tmp',
            '*.lock',
            '*.min.js',
            '*.min.css',
            '*.map',
            '*.jpg',
            '*.jpeg',
            '*.png',
            '*.gif',
            '*.svg',
            '*.ico',
            '*.woff',
            '*.woff2',
            '*.ttf',
            '*.eot',
            '*.pdf',
            '*.zip',
            '*.tar',
            '*.gz'
        }
        
        # Special files to always include
        self.special_files = {
            'composer.json',
            'package.json',
            '.env.example',
            'artisan',
            'webpack.mix.js',
            'vite.config.js',
            'tailwind.config.js'
        }
    
    def should_include_file(self, file_path: Path) -> bool:
        """Determine if a file should be included in the scan."""
        
        # Check file size
        try:
            if file_path.stat().st_size > self.max_file_size:
                return False
        except (OSError, FileNotFoundError):
            return False
        
        # Check if it's a special file
        if file_path.name in self.special_files:
            return True
        
        # Check exclude patterns
        for pattern in self.exclude_patterns:
            if file_path.match(pattern):
                return False
        
        # Check include patterns
        for pattern in self.include_patterns:
            if file_path.match(pattern):
                return True
        
        return False
    
    def should_include_directory(self, dir_path: Path) -> bool:
        """Determine if a directory should be scanned."""
        relative_path = dir_path.relative_to(self.project_path)
        
        # Check if directory is explicitly excluded
        for exclude_dir in self.exclude_dirs:
            if str(relative_path).startswith(exclude_dir):
                return False
        
        # Check if directory is in include list or is a parent of an included directory
        for include_dir in self.include_dirs:
            if (str(relative_path) == include_dir or 
                str(relative_path).startswith(include_dir + '/') or
                include_dir.startswith(str(relative_path) + '/')):
                return True
        
        # Include root directory
        if relative_path == Path('.'):
            return True
        
        return False
    
    def extract_file_metadata(self, file_path: Path) -> Dict:
        """Extract metadata from a file for better indexing."""
        metadata = {
            'file_path': str(file_path.relative_to(self.project_path)),
            'file_name': file_path.name,
            'file_type': file_path.suffix,
            'file_size': 0,
            'functions': [],
            'classes': [],
            'routes': [],
            'models': [],
            'controllers': []
        }
        
        try:
            metadata['file_size'] = file_path.stat().st_size
            
            # Read file content for PHP files to extract more metadata
            if file_path.suffix == '.php':
                content = file_path.read_text(encoding='utf-8', errors='ignore')
                metadata.update(self._extract_php_metadata(content, file_path))
            
        except Exception as e:
            console.print(f"[yellow]Warning: Could not extract metadata from {file_path}: {e}[/yellow]")
        
        return metadata
    
    def _extract_php_metadata(self, content: str, file_path: Path) -> Dict:
        """Extract PHP-specific metadata from file content."""
        metadata = {
            'functions': [],
            'classes': [],
            'routes': [],
            'models': [],
            'controllers': []
        }
        
        # Extract class names
        class_pattern = r'class\s+(\w+)'
        metadata['classes'] = re.findall(class_pattern, content)
        
        # Extract function names
        function_pattern = r'(?:public|private|protected)?\s*function\s+(\w+)'
        metadata['functions'] = re.findall(function_pattern, content)
        
        # Extract route definitions
        route_pattern = r'Route::\w+\([\'"]([^\'"]+)[\'"]'
        metadata['routes'] = re.findall(route_pattern, content)
        
        # Determine if it's a model
        if 'app/Models' in str(file_path) or 'extends Model' in content:
            metadata['models'] = metadata['classes']
        
        # Determine if it's a controller
        if 'app/Http/Controllers' in str(file_path) or 'extends Controller' in content:
            metadata['controllers'] = metadata['classes']
        
        return metadata
    
    def scan_project(self) -> List[Dict]:
        """Scan the Laravel project and return a list of relevant files with metadata."""
        files_data = []
        scanned_count = 0
        included_count = 0
        
        console.print(f"[blue]Scanning Laravel project: {self.project_path}[/blue]")
        
        if not self.project_path.exists():
            console.print(f"[red]Project path does not exist: {self.project_path}[/red]")
            return files_data
        
        # Walk through the project directory
        for root, dirs, files in os.walk(self.project_path):
            root_path = Path(root)
            
            # Filter directories in-place to avoid scanning excluded directories
            dirs[:] = [d for d in dirs if self.should_include_directory(root_path / d)]
            
            # Skip this directory if it shouldn't be included
            if not self.should_include_directory(root_path):
                continue
            
            for file in files:
                file_path = root_path / file
                scanned_count += 1
                
                if self.should_include_file(file_path):
                    try:
                        # Extract file content and metadata
                        content = file_path.read_text(encoding='utf-8', errors='ignore')
                        metadata = self.extract_file_metadata(file_path)
                        
                        file_data = {
                            'path': file_path,
                            'content': content,
                            'metadata': metadata
                        }
                        
                        files_data.append(file_data)
                        included_count += 1
                        
                        # Progress indicator
                        if included_count % 10 == 0:
                            console.print(f"[green]Processed {included_count} files...[/green]")
                        
                    except Exception as e:
                        console.print(f"[yellow]Warning: Could not read {file_path}: {e}[/yellow]")
        
        console.print(f"[green]Scan complete: {included_count} files included out of {scanned_count} scanned[/green]")
        
        # Print summary by file type
        self._print_scan_summary(files_data)
        
        return files_data
    
    def _print_scan_summary(self, files_data: List[Dict]):
        """Print a summary of scanned files by type and directory."""
        if not files_data:
            return
        
        file_types = {}
        directories = {}
        
        for file_data in files_data:
            metadata = file_data['metadata']
            file_type = metadata['file_type'] or 'no_extension'
            file_dir = str(Path(metadata['file_path']).parent)
            
            file_types[file_type] = file_types.get(file_type, 0) + 1
            directories[file_dir] = directories.get(file_dir, 0) + 1
        
        console.print("\n[blue]📊 Scan Summary:[/blue]")
        
        console.print("\n[cyan]File Types:[/cyan]")
        for file_type, count in sorted(file_types.items()):
            console.print(f"  {file_type}: {count} files")
        
        console.print("\n[cyan]Top Directories:[/cyan]")
        sorted_dirs = sorted(directories.items(), key=lambda x: x[1], reverse=True)
        for directory, count in sorted_dirs[:10]:  # Show top 10
            console.print(f"  {directory}: {count} files") 