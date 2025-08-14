"""
Chat Interface
Handles conversation with the Laravel codebase using OpenAI and vector similarity search.
"""

import os
from typing import List, Dict, Any, Optional
from langchain.chains import ConversationalRetrievalChain
from langchain.memory import ConversationBufferWindowMemory
from langchain_openai import ChatOpenAI
from langchain.prompts import PromptTemplate
from langchain.schema import Document
from rich.console import Console

console = Console()

class ChatInterface:
    """Chat interface for interacting with the Laravel codebase."""
    
    def __init__(self, model_name: str = "gpt-4o-mini", temperature: float = 0.1):
        """Initialize the chat interface with OpenAI model and conversation memory."""
        
        # Initialize OpenAI Chat model
        api_key = os.getenv("OPENAI_API_KEY")
        if not api_key:
            raise ValueError("OPENAI_API_KEY environment variable not set")
        
        self.llm = ChatOpenAI(
            openai_api_key=api_key,
            model_name=model_name,
            temperature=temperature,
            max_tokens=2000
        )
        
        # Initialize conversation memory
        self.memory = ConversationBufferWindowMemory(
            k=5,  # Keep last 5 exchanges
            memory_key="chat_history",
            return_messages=True,
            output_key="answer"
        )
        
        # Create custom prompt template for Laravel codebase
        self.prompt_template = self._create_prompt_template()
        
        self.qa_chain = None
    
    def _create_prompt_template(self) -> PromptTemplate:
        """Create a custom prompt template for Laravel codebase questions."""
        
        template = """You are an expert Laravel developer and code analyst. You're helping a developer understand their Laravel codebase.

Use the following pieces of code from the Laravel project to answer the question. If you don't know the answer based on the provided code, just say so - don't make up information.

When referencing code:
- Always mention the file path and relevant line numbers when available
- Explain the purpose and functionality of code snippets
- Highlight relationships between different parts of the codebase (models, controllers, routes, etc.)
- Point out Laravel-specific patterns, conventions, and best practices
- Suggest improvements or potential issues if relevant

Code Context:
{context}

Previous Conversation:
{chat_history}

Current Question: {question}

Please provide a detailed, helpful answer about the Laravel codebase:"""

        return PromptTemplate(
            template=template,
            input_variables=["context", "chat_history", "question"]
        )
    
    def setup_qa_chain(self, vectorstore) -> bool:
        """Set up the QA chain with the vector store retriever."""
        try:
            # Create retriever with custom search parameters
            retriever = vectorstore.as_retriever(
                search_type="similarity",
                search_kwargs={
                    "k": 8  # Retrieve more context for better answers
                }
            )
            
            # Create the conversational retrieval chain
            self.qa_chain = ConversationalRetrievalChain.from_llm(
                llm=self.llm,
                retriever=retriever,
                memory=self.memory,
                combine_docs_chain_kwargs={"prompt": self.prompt_template},
                return_source_documents=True,
                verbose=False,
                max_tokens_limit=3000
            )
            
            return True
            
        except Exception as e:
            console.print(f"[red]Error setting up QA chain: {str(e)}[/red]")
            return False
    
    def get_response(self, question: str, vectorstore) -> str:
        """Get a response to a question about the codebase."""
        try:
            # Set up QA chain if not already done
            if not self.qa_chain:
                if not self.setup_qa_chain(vectorstore):
                    return "Sorry, I couldn't set up the chat interface. Please try again."
            
            # Get response from the chain
            result = self.qa_chain({
                "question": question,
                "chat_history": self.memory.chat_memory.messages
            })
            
            response = result["answer"]
            source_docs = result.get("source_documents", [])
            
            # Enhance response with source information
            enhanced_response = self._enhance_response_with_sources(response, source_docs)
            
            return enhanced_response
            
        except Exception as e:
            console.print(f"[red]Error getting response: {str(e)}[/red]")
            return f"Sorry, I encountered an error while processing your question: {str(e)}"
    
    def _enhance_response_with_sources(self, response: str, source_docs: List[Document]) -> str:
        """Enhance the response with information about source files."""
        if not source_docs:
            return response
        
        # Group sources by file
        sources_by_file = {}
        for doc in source_docs:
            file_path = doc.metadata.get('source', 'Unknown file')
            component_type = doc.metadata.get('component_type', '')
            
            if file_path not in sources_by_file:
                sources_by_file[file_path] = {
                    'component_type': component_type,
                    'functions': set(),
                    'classes': set()
                }
            
            # Extract function and class names from metadata
            functions = doc.metadata.get('functions', '')
            classes = doc.metadata.get('classes', '')
            
            if functions:
                sources_by_file[file_path]['functions'].update(functions.split(', '))
            if classes:
                sources_by_file[file_path]['classes'].update(classes.split(', '))
        
        # Build sources section
        sources_text = "\n\n---\n\n**📁 Sources consulted:**\n"
        
        for file_path, info in sources_by_file.items():
            # Add emoji based on component type
            emoji = self._get_file_emoji(info['component_type'])
            sources_text += f"\n{emoji} `{file_path}`"
            
            if info['component_type']:
                sources_text += f" ({info['component_type']})"
            
            # Add classes and functions if available
            if info['classes']:
                clean_classes = [c for c in info['classes'] if c.strip()]
                if clean_classes:
                    sources_text += f"\n  - Classes: {', '.join(clean_classes)}"
            
            if info['functions']:
                clean_functions = [f for f in info['functions'] if f.strip()]
                if clean_functions:
                    sources_text += f"\n  - Functions: {', '.join(clean_functions[:5])}"  # Limit to 5
                    if len(clean_functions) > 5:
                        sources_text += f" (and {len(clean_functions) - 5} more)"
        
        return response + sources_text
    
    def _get_file_emoji(self, component_type: str) -> str:
        """Get emoji for different component types."""
        emoji_map = {
            'controller': '🎮',
            'model': '📊',
            'route': '🛣️',
            'migration': '🗄️',
            'view': '🎨',
            'config': '⚙️',
            'service': '🔧',
            'middleware': '🔐'
        }
        return emoji_map.get(component_type, '📄')
    
    def clear_memory(self):
        """Clear the conversation memory."""
        self.memory.clear()
        console.print("[yellow]Conversation memory cleared.[/yellow]")
    
    def get_conversation_history(self) -> List[Dict]:
        """Get the current conversation history."""
        messages = []
        for message in self.memory.chat_memory.messages:
            messages.append({
                "type": message.__class__.__name__,
                "content": message.content
            })
        return messages
    
    def ask_targeted_question(self, question: str, vectorstore, 
                            component_type: Optional[str] = None,
                            file_pattern: Optional[str] = None) -> str:
        """Ask a question with targeted search filters."""
        try:
            # Build filter for targeted search
            filter_dict = {}
            if component_type:
                filter_dict["component_type"] = component_type
            
            # Perform targeted search
            if filter_dict:
                retriever = vectorstore.as_retriever(
                    search_type="similarity",
                    search_kwargs={
                        "k": 6,
                        "filter": filter_dict
                    }
                )
                
                # Create temporary chain for this specific query
                temp_chain = ConversationalRetrievalChain.from_llm(
                    llm=self.llm,
                    retriever=retriever,
                    memory=self.memory,
                    combine_docs_chain_kwargs={"prompt": self.prompt_template},
                    return_source_documents=True,
                    verbose=False
                )
                
                result = temp_chain({
                    "question": question,
                    "chat_history": self.memory.chat_memory.messages
                })
                
                response = result["answer"]
                source_docs = result.get("source_documents", [])
                
                return self._enhance_response_with_sources(response, source_docs)
            else:
                # Fall back to regular question
                return self.get_response(question, vectorstore)
                
        except Exception as e:
            console.print(f"[red]Error in targeted question: {str(e)}[/red]")
            return self.get_response(question, vectorstore)
    
    def suggest_related_questions(self, current_question: str, vectorstore) -> List[str]:
        """Suggest related questions based on the current question and codebase."""
        suggestions = []
        
        # Get relevant documents for the current question
        try:
            docs = vectorstore.similarity_search(current_question, k=3)
            
            # Extract component types and file paths
            component_types = set()
            file_paths = set()
            
            for doc in docs:
                component_type = doc.metadata.get('component_type')
                if component_type:
                    component_types.add(component_type)
                
                file_path = doc.metadata.get('source', '')
                if file_path:
                    file_paths.add(file_path.split('/')[0] if '/' in file_path else file_path)
            
            # Generate suggestions based on found components
            for comp_type in component_types:
                if comp_type == 'controller':
                    suggestions.append(f"What routes are defined for the {comp_type}s in this codebase?")
                    suggestions.append(f"How are the {comp_type}s structured in this application?")
                elif comp_type == 'model':
                    suggestions.append(f"What relationships are defined in the {comp_type}s?")
                    suggestions.append(f"What database tables are used by these {comp_type}s?")
                elif comp_type == 'migration':
                    suggestions.append("What is the database schema structure?")
                    suggestions.append("What tables and relationships are defined?")
            
            # Limit to 3 suggestions
            suggestions = suggestions[:3]
            
        except Exception as e:
            console.print(f"[yellow]Could not generate suggestions: {e}[/yellow]")
        
        return suggestions 