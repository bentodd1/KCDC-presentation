"""
Document Processor
Handles code chunking, embedding generation, and ChromaDB vector database operations.
"""

import os
import uuid
from pathlib import Path
from typing import List, Dict, Any, Optional
import tiktoken
from langchain.text_splitter import RecursiveCharacterTextSplitter
from langchain.schema import Document
from langchain_openai import OpenAIEmbeddings
from langchain_community.vectorstores import Chroma
from rich.console import Console
from rich.progress import Progress, track

console = Console()

class DocumentProcessor:
    """Processes code files for vector database storage and retrieval."""
    
    def __init__(self, 
                 chunk_size: int = 1000, 
                 chunk_overlap: int = 200,
                 db_directory: str = "chroma_db"):
        
        self.chunk_size = chunk_size
        self.chunk_overlap = chunk_overlap
        self.db_directory = db_directory
        
        # Initialize OpenAI embeddings
        api_key = os.getenv("OPENAI_API_KEY")
        if not api_key:
            raise ValueError("OPENAI_API_KEY environment variable not set")
        
        self.embeddings = OpenAIEmbeddings(
            openai_api_key=api_key,
            model="text-embedding-3-small"  # More cost-effective embedding model
        )
        
        # Initialize text splitter optimized for code
        self.text_splitter = RecursiveCharacterTextSplitter(
            chunk_size=self.chunk_size,
            chunk_overlap=self.chunk_overlap,
            length_function=len,
            separators=[
                "\n\nclass ",
                "\n\nfunction ",
                "\n\npublic function ",
                "\n\nprivate function ",
                "\n\nprotected function ",
                "\n\n<?php",
                "\n\n",
                "\n",
                " ",
                ""
            ]
        )
        
        # Initialize tokenizer for token counting
        self.tokenizer = tiktoken.get_encoding("cl100k_base")
        self.vectorstore = None
    
    def count_tokens(self, text: str) -> int:
        """Count tokens in text using tiktoken."""
        return len(self.tokenizer.encode(text))
    
    def create_code_chunks(self, file_data: Dict) -> List[Document]:
        """Create optimized chunks from code file data."""
        content = file_data['content']
        metadata = file_data['metadata']
        file_path = metadata['file_path']
        
        # Create base metadata for all chunks
        base_metadata = {
            'source': file_path,
            'file_name': metadata['file_name'],
            'file_type': metadata['file_type'],
            'file_size': metadata['file_size'],
            'functions': ', '.join(metadata['functions'][:10]),  # Limit to avoid too long metadata
            'classes': ', '.join(metadata['classes'][:10]),
            'routes': ', '.join(metadata['routes'][:10]),
            'chunk_type': 'code'
        }
        
        # Add specific metadata based on file type
        if 'app/Http/Controllers' in file_path:
            base_metadata['component_type'] = 'controller'
        elif 'app/Models' in file_path:
            base_metadata['component_type'] = 'model'
        elif 'routes/' in file_path:
            base_metadata['component_type'] = 'route'
        elif 'database/migrations' in file_path:
            base_metadata['component_type'] = 'migration'
        elif 'resources/views' in file_path:
            base_metadata['component_type'] = 'view'
        elif 'config/' in file_path:
            base_metadata['component_type'] = 'config'
        
        # Handle different file types differently
        if metadata['file_type'] == '.php':
            return self._create_php_chunks(content, base_metadata)
        elif metadata['file_type'] == '.json':
            return self._create_json_chunks(content, base_metadata)
        elif metadata['file_type'] in ['.blade.php']:
            return self._create_blade_chunks(content, base_metadata)
        else:
            return self._create_generic_chunks(content, base_metadata)
    
    def _create_php_chunks(self, content: str, base_metadata: Dict) -> List[Document]:
        """Create chunks optimized for PHP files."""
        chunks = []
        
        # Try to split by functions and classes first
        lines = content.split('\n')
        current_chunk = []
        current_tokens = 0
        in_function = False
        in_class = False
        brace_count = 0
        
        for line in lines:
            line_tokens = self.count_tokens(line)
            
            # Track if we're in a function or class
            if 'function ' in line or 'class ' in line:
                # If current chunk is getting too large, save it
                if current_tokens + line_tokens > self.chunk_size and current_chunk:
                    chunk_content = '\n'.join(current_chunk)
                    chunk_metadata = base_metadata.copy()
                    chunk_metadata['chunk_id'] = str(uuid.uuid4())
                    chunks.append(Document(page_content=chunk_content, metadata=chunk_metadata))
                    current_chunk = []
                    current_tokens = 0
            
            current_chunk.append(line)
            current_tokens += line_tokens
            
            # If chunk is getting too large, split it
            if current_tokens > self.chunk_size:
                chunk_content = '\n'.join(current_chunk)
                chunk_metadata = base_metadata.copy()
                chunk_metadata['chunk_id'] = str(uuid.uuid4())
                chunks.append(Document(page_content=chunk_content, metadata=chunk_metadata))
                current_chunk = []
                current_tokens = 0
        
        # Add remaining content
        if current_chunk:
            chunk_content = '\n'.join(current_chunk)
            chunk_metadata = base_metadata.copy()
            chunk_metadata['chunk_id'] = str(uuid.uuid4())
            chunks.append(Document(page_content=chunk_content, metadata=chunk_metadata))
        
        # If no chunks were created, fall back to text splitter
        if not chunks:
            text_chunks = self.text_splitter.split_text(content)
            for i, chunk_text in enumerate(text_chunks):
                chunk_metadata = base_metadata.copy()
                chunk_metadata['chunk_id'] = str(uuid.uuid4())
                chunk_metadata['chunk_index'] = i
                chunks.append(Document(page_content=chunk_text, metadata=chunk_metadata))
        
        return chunks
    
    def _create_blade_chunks(self, content: str, base_metadata: Dict) -> List[Document]:
        """Create chunks optimized for Blade template files."""
        # For Blade files, split by sections and components
        text_chunks = self.text_splitter.split_text(content)
        chunks = []
        
        for i, chunk_text in enumerate(text_chunks):
            chunk_metadata = base_metadata.copy()
            chunk_metadata['chunk_id'] = str(uuid.uuid4())
            chunk_metadata['chunk_index'] = i
            chunk_metadata['chunk_type'] = 'blade_template'
            chunks.append(Document(page_content=chunk_text, metadata=chunk_metadata))
        
        return chunks
    
    def _create_json_chunks(self, content: str, base_metadata: Dict) -> List[Document]:
        """Create chunks for JSON configuration files."""
        # For JSON files, usually keep them as single chunks unless very large
        if self.count_tokens(content) <= self.chunk_size:
            chunk_metadata = base_metadata.copy()
            chunk_metadata['chunk_id'] = str(uuid.uuid4())
            chunk_metadata['chunk_type'] = 'json_config'
            return [Document(page_content=content, metadata=chunk_metadata)]
        
        # If too large, split by text splitter
        text_chunks = self.text_splitter.split_text(content)
        chunks = []
        
        for i, chunk_text in enumerate(text_chunks):
            chunk_metadata = base_metadata.copy()
            chunk_metadata['chunk_id'] = str(uuid.uuid4())
            chunk_metadata['chunk_index'] = i
            chunk_metadata['chunk_type'] = 'json_config'
            chunks.append(Document(page_content=chunk_text, metadata=chunk_metadata))
        
        return chunks
    
    def _create_generic_chunks(self, content: str, base_metadata: Dict) -> List[Document]:
        """Create generic chunks for other file types."""
        text_chunks = self.text_splitter.split_text(content)
        chunks = []
        
        for i, chunk_text in enumerate(text_chunks):
            chunk_metadata = base_metadata.copy()
            chunk_metadata['chunk_id'] = str(uuid.uuid4())
            chunk_metadata['chunk_index'] = i
            chunks.append(Document(page_content=chunk_text, metadata=chunk_metadata))
        
        return chunks
    
    def process_and_index_files(self, files_data: List[Dict]) -> bool:
        """Process files and index them in ChromaDB."""
        try:
            all_documents = []
            total_tokens = 0
            
            console.print("[yellow]Processing files and creating chunks...[/yellow]")
            
            with Progress() as progress:
                task = progress.add_task("Processing files...", total=len(files_data))
                
                for file_data in files_data:
                    try:
                        chunks = self.create_code_chunks(file_data)
                        all_documents.extend(chunks)
                        
                        # Count tokens for cost estimation
                        for chunk in chunks:
                            total_tokens += self.count_tokens(chunk.page_content)
                        
                        progress.advance(task)
                        
                    except Exception as e:
                        console.print(f"[red]Error processing {file_data['metadata']['file_path']}: {e}[/red]")
                        continue
            
            console.print(f"[green]Created {len(all_documents)} chunks from {len(files_data)} files[/green]")
            console.print(f"[blue]Total tokens: {total_tokens:,} (estimated cost: ${total_tokens * 0.00002:.4f})[/blue]")
            
            if not all_documents:
                console.print("[red]No documents to index![/red]")
                return False
            
            # Create ChromaDB vector store
            console.print("[yellow]Creating vector database...[/yellow]")
            
            # Remove existing database if it exists
            if Path(self.db_directory).exists():
                import shutil
                shutil.rmtree(self.db_directory)
            
            self.vectorstore = Chroma.from_documents(
                documents=all_documents,
                embedding=self.embeddings,
                persist_directory=self.db_directory,
                collection_name="laravel_codebase"
            )
            
            # Persist the database
            self.vectorstore.persist()
            
            console.print(f"[green]✅ Successfully indexed {len(all_documents)} chunks to ChromaDB![/green]")
            return True
            
        except Exception as e:
            console.print(f"[red]Error during indexing: {str(e)}[/red]")
            return False
    
    def load_existing_vectorstore(self) -> bool:
        """Load existing ChromaDB vector store."""
        try:
            if not Path(self.db_directory).exists():
                console.print(f"[red]Vector database directory does not exist: {self.db_directory}[/red]")
                return False
            
            self.vectorstore = Chroma(
                persist_directory=self.db_directory,
                embedding_function=self.embeddings,
                collection_name="laravel_codebase"
            )
            
            # Test the vector store
            result = self.vectorstore.similarity_search("test", k=1)
            console.print(f"[green]Loaded existing vector database with {len(result)} test results[/green]")
            return True
            
        except Exception as e:
            console.print(f"[red]Error loading existing vector store: {str(e)}[/red]")
            return False
    
    def search_similar_code(self, query: str, k: int = 5, filter_dict: Optional[Dict] = None) -> List[Document]:
        """Search for similar code chunks using vector similarity."""
        if not self.vectorstore:
            raise ValueError("Vector store not initialized. Run process_and_index_files first.")
        
        try:
            if filter_dict:
                results = self.vectorstore.similarity_search(
                    query, 
                    k=k, 
                    filter=filter_dict
                )
            else:
                results = self.vectorstore.similarity_search(query, k=k)
            
            return results
            
        except Exception as e:
            console.print(f"[red]Error during similarity search: {str(e)}[/red]")
            return []
    
    def get_retriever(self, k: int = 5):
        """Get a retriever for use with LangChain chains."""
        if not self.vectorstore:
            raise ValueError("Vector store not initialized.")
        
        return self.vectorstore.as_retriever(
            search_type="similarity",
            search_kwargs={"k": k}
        ) 