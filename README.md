# Laravel Codebase Chat Interface

Presentation link https://docs.google.com/presentation/d/1n8EwTGo-jDIYSmbz69wTOqRA6XKjaOs1hRQVYLew7ng/edit?usp=sharing

A sophisticated chat interface for talking to your Laravel codebase using ChromaDB vector database, LangChain, and OpenAI API. Ask questions about your code in natural language and get intelligent, context-aware responses.

## 🚀 Features

- **Intelligent Code Scanning**: Automatically scans and indexes your Laravel project structure
- **Vector Database**: Uses ChromaDB for efficient similarity search across your codebase
- **Conversational AI**: Powered by OpenAI GPT-4o-mini for natural language understanding
- **Laravel-Aware**: Understands Laravel conventions, patterns, and relationships
- **Context-Rich Responses**: Provides file paths, function names, and code relationships
- **Cost-Effective**: Uses optimized models and chunking for minimal API costs
- **Interactive CLI**: Beautiful terminal interface with progress indicators and rich formatting

## 📋 Requirements

- Python 3.8+
- OpenAI API key
- Laravel project to analyze

## 📦 Installation

1. **Clone or download this project**
   ```bash
   git clone <repository-url>
   cd laravel-codebase-chat
   ```

2. **Install dependencies**
   ```bash
   pip install -r requirements.txt
   ```

3. **Set up environment variables**
   ```bash
   # Create .env file with your OpenAI API key
   echo "OPENAI_API_KEY=your_api_key_here" > .env
   ```

## 🎯 Usage

### Basic Usage

```bash
python main.py
```

This will analyze the default Laravel project path (`/Users/bentodd/PhpstormProjects/odds-tracker`) and start the chat interface.

### Custom Project Path

```bash
python main.py /path/to/your/laravel/project
```

### Force Reindexing

```bash
python main.py --reindex
```

### CLI Options

- `laravel_path`: Path to your Laravel project (default: `/Users/bentodd/PhpstormProjects/odds-tracker`)
- `--reindex`: Force reindexing of the codebase
- `--help`: Show help message

## 💬 Example Questions

Once the chat interface is running, you can ask questions like:

### General Architecture
- "What is the overall structure of this Laravel application?"
- "How are the models organized in this project?"
- "What routes are defined in this application?"

### Specific Components
- "Show me all the controllers and their methods"
- "What database migrations exist?"
- "How is user authentication implemented?"

### Code Relationships
- "What models are related to the User model?"
- "Which controllers use the Product model?"
- "What middleware is applied to the API routes?"

### Functionality
- "How does the payment processing work?"
- "What validation rules are defined?"
- "How are file uploads handled?"

## 🏗️ Project Structure

```
├── main.py                 # Main application entry point
├── code_scanner.py         # Laravel project scanner
├── document_processor.py   # Code chunking and embedding
├── chat_interface.py       # Conversational AI interface
├── utils.py               # Utility functions
├── requirements.txt       # Python dependencies
├── .env                   # Environment variables
└── chroma_db/            # Vector database (created automatically)
```

## 📊 What Gets Indexed

The scanner intelligently indexes:

### ✅ Included Files
- **PHP Files**: Controllers, Models, Services, Middleware
- **Routes**: Web routes, API routes, console routes
- **Database**: Migrations, seeders, factories
- **Views**: Blade templates (key templates only)
- **Config**: Application configuration files
- **Special Files**: `composer.json`, `.env.example`, `artisan`

### ❌ Excluded Files
- Vendor dependencies (`vendor/`)
- Node modules (`node_modules/`)
- Storage files (`storage/`)
- Cache files (`bootstrap/cache/`)
- Compiled assets (`public/build/`)
- Binary files, images, logs
- Files larger than 100KB

## 💰 Cost Estimation

The system provides cost estimates based on current OpenAI pricing:

- **Initial Indexing**: ~$0.01-0.10 (one-time cost)
- **Per Query**: ~$0.001-0.005
- **100 Queries**: ~$0.10-0.50
- **1000 Queries**: ~$1.00-5.00

*Costs vary based on codebase size and query complexity*

## 🔧 Configuration

### Chunking Parameters
```python
# In document_processor.py
chunk_size = 1000        # Maximum tokens per chunk
chunk_overlap = 200      # Overlap between chunks
```

### Model Settings
```python
# In chat_interface.py
model_name = "gpt-4o-mini"   # OpenAI model
temperature = 0.1            # Response creativity (0-1)
max_tokens = 2000           # Maximum response length
```

### Memory Settings
```python
# In chat_interface.py
k = 5  # Number of conversation exchanges to remember
```

## 🚀 Advanced Features

### Targeted Queries
The system can filter searches by component type:
- Controllers: `component_type=controller`
- Models: `component_type=model`
- Routes: `component_type=route`
- Migrations: `component_type=migration`

### Source Attribution
All responses include:
- File paths of consulted code
- Function and class names
- Component types with emojis
- Relevant code snippets

### Conversation Memory
- Maintains context across questions
- Remembers previous discussions
- Can reference earlier conversations

## 🔍 How It Works

1. **Scanning**: Intelligently scans Laravel project structure
2. **Chunking**: Breaks code into semantic chunks optimized for retrieval
3. **Embedding**: Creates vector embeddings using OpenAI's text-embedding-3-small
4. **Indexing**: Stores embeddings in ChromaDB with rich metadata
5. **Retrieval**: Uses similarity search to find relevant code context
6. **Generation**: GPT-4o-mini generates responses using retrieved context

## 🐛 Troubleshooting

### Common Issues

**"OPENAI_API_KEY environment variable not set"**
- Ensure your .env file contains a valid OpenAI API key

**"Project path does not exist"**
- Verify the Laravel project path is correct
- Ensure the path contains `artisan`, `composer.json`, etc.

**"No files found to index"**
- Check that your Laravel project has the expected structure
- Ensure file permissions allow reading

**Import errors**
- Run `pip install -r requirements.txt` to install all dependencies
- Check Python version (3.8+ required)

### Performance Tips

- **First run**: Initial indexing may take 2-5 minutes for large projects
- **Subsequent runs**: Loading existing index is much faster
- **Memory usage**: ChromaDB index is stored locally and reused
- **API costs**: Monitor usage in OpenAI dashboard

## 📝 File Summaries

### `main.py`
- **Purpose**: Main application entry point and CLI interface
- **Features**: Argument parsing, environment validation, chat loop orchestration
- **Dependencies**: Typer for CLI, Rich for formatting

### `code_scanner.py`
- **Purpose**: Intelligent Laravel project scanner with file filtering
- **Features**: Pattern-based inclusion/exclusion, metadata extraction, PHP parsing
- **Key Methods**: `scan_project()`, `should_include_file()`, `extract_file_metadata()`

### `document_processor.py`
- **Purpose**: Code chunking, embedding generation, and ChromaDB operations
- **Features**: Smart PHP chunking, token counting, vector store management
- **Key Methods**: `process_and_index_files()`, `create_code_chunks()`, `search_similar_code()`

### `chat_interface.py`
- **Purpose**: Conversational AI interface with memory and context management
- **Features**: Custom prompts, conversation memory, source attribution
- **Key Methods**: `get_response()`, `setup_qa_chain()`, `enhance_response_with_sources()`

### `utils.py`
- **Purpose**: Utility functions for validation, formatting, and project analysis
- **Features**: Laravel validation, cost estimation, project summaries
- **Key Methods**: `validate_laravel_project()`, `estimate_costs()`, `create_project_summary()`

## 🤝 Contributing

Contributions are welcome! Please feel free to submit pull requests or open issues for bugs and feature requests.

## 📄 License

This project is open source and available under the MIT License.

---

**Happy coding! 🚀** Ask your Laravel codebase anything and get intelligent, contextual answers. # KCDC-presentation
