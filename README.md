# ReviewStack Backend

This is the backend for the ReviewStack VS Code extension. It provides the AI-powered features for code review and understanding.

## Features

- **Code Analysis**: Analyzes code to provide insights and suggestions.
- **LLM Integration**: Connects to Large Language Models like Gemini and Ollama to provide natural language understanding and generation capabilities.
- **Retrieval Augmented Generation (RAG)**: Uses RAG to provide context-aware responses based on the repository's content.

## Project Structure

- `main.py`: The main entry point for the backend server.
- `agent.py`: Contains the logic for the AI agent.
- `indexer.py`: Handles indexing of the repository for efficient retrieval.
- `retrieval.py`: Implements the RAG functionality.
- `llm/`: Contains the modules for interacting with different LLMs.
- `parsers/`: Contains parsers for different file types.
- `prompts/`: Contains prompt templates for the LLMs.
- `settings/`: Contains configuration for the application.
- `tests/`: Contains tests for the backend.

## Getting Started

### Prerequisites

- Python 3.8+
- Pip

### Installation

1.  Clone the repository.
2.  Navigate to the `reviewstack_backend` directory.
3.  Install the dependencies:

    ```bash
    pip install -r requirements.txt
    ```

### Running the server

```bash
uvicorn main:app --reload
```

## Contributing

Contributions are welcome! Please open an issue or submit a pull request.
