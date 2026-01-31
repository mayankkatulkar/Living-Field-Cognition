# Contributing to Living Field Cognition

Thank you for your interest in contributing to Living Field Cognition! This document provides guidelines for contributing.

## Code of Conduct

Please be respectful and constructive in all interactions.

## Getting Started

### Development Setup

1. **Clone the repository**
   ```bash
   git clone https://github.com/your-org/living-field-cognition.git
   cd living-field-cognition
   ```

2. **Create a virtual environment**
   ```bash
   python -m venv venv
   source venv/bin/activate  # On Windows: venv\Scripts\activate
   ```

3. **Install dependencies**
   ```bash
   pip install -e ".[dev]"
   ```

4. **Set up environment variables**
   ```bash
   cp .env.example .env
   # Edit .env with your configuration
   ```

5. **Run database migrations**
   ```bash
   alembic upgrade head
   ```

6. **Run the development server**
   ```bash
   uvicorn app.main:app --reload
   ```

### Running Tests

```bash
pytest -v tests/
```

### Linting

```bash
ruff check .
ruff check --fix .  # Auto-fix issues
```

## How to Contribute

### Reporting Bugs

- Use the GitHub issue tracker
- Include steps to reproduce
- Include expected vs actual behavior
- Include environment details (Python version, OS)

### Suggesting Features

- Open a GitHub issue with the "enhancement" label
- Describe the use case and proposed solution
- Be open to discussion on alternative approaches

### Pull Requests

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/amazing-feature`)
3. Make your changes
4. Add tests for new functionality
5. Ensure all tests pass (`pytest`)
6. Ensure code passes linting (`ruff check .`)
7. Commit your changes (`git commit -m 'Add amazing feature'`)
8. Push to your fork (`git push origin feature/amazing-feature`)
9. Open a Pull Request

### Commit Messages

- Use present tense ("Add feature" not "Added feature")
- Use imperative mood ("Move cursor to..." not "Moves cursor to...")
- Limit the first line to 72 characters
- Reference issues and PRs when relevant

## Code Style

- Follow PEP 8 (enforced by Ruff)
- Use type hints for function parameters and return values
- Write docstrings for public functions and classes
- Keep functions focused and reasonably sized

## Architecture Guidelines

### LFC Philosophy

When contributing, remember the core LFC principles:

1. **Field-first design** - The field is the primary entity
2. **Energy-based cognition** - Nodes have energy that decays and is boosted
3. **Coupling instead of routing** - Nodes influence each other via weighted edges
4. **Anytime learning** - The field updates continuously

### Code Organization

- `app/models/` - SQLAlchemy database models
- `app/schemas/` - Pydantic request/response schemas
- `app/routers/` - FastAPI route handlers
- `app/services/` - Business logic layer
- `app/orchestrator/` - Field physics implementation
- `app/security/` - Authentication and security utilities

### Testing Guidelines

- Write tests for all new features
- Use pytest fixtures for common setup
- Test both success and error cases
- Use async tests for database operations

## License

By contributing, you agree that your contributions will be licensed under the Apache 2.0 License.

## Questions?

Feel free to open an issue for any questions about contributing.
