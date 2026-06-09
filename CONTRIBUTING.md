# Contributing to CortexTrace

Thank you for your interest in contributing to CortexTrace! We welcome contributions from the community.

## Getting Started

### Prerequisites

- Python 3.11+
- PostgreSQL 14+ (or SQLite for development)
- Node.js 18+ (for frontend development)

### Development Setup

```bash
# Clone the repository
git clone https://github.com/cortextrace/cortextrace.git
cd cortextrace

# Backend setup
cd backend
python -m venv venv
source venv/bin/activate  # or venv\Scripts\activate on Windows
pip install -r requirements.txt
alembic upgrade head
uvicorn app.main:app --reload

# Frontend setup (optional)
cd frontend
npm install
npm run dev
```

## Project Structure

```
cortextrace/
├── backend/              # FastAPI backend
│   ├── app/
│   │   ├── api/         # API routes
│   │   ├── core/        # Core functionality
│   │   ├── db/          # Database configuration
│   │   ├── models/      # Database models
│   │   ├── services/    # Business logic
│   │   └── main.py      # Application entry point
│   ├── tests/           # Test suite
│   └── requirements.txt
├── cortextrace_sdk/     # Python SDK
├── typescript-sdk/      # TypeScript SDK
├── frontend/            # React frontend
└── examples/            # Example applications
```

## Development Workflow

1. Fork the repository
2. Create a feature branch: `git checkout -b feature/my-feature`
3. Make your changes
4. Write tests for new functionality
5. Ensure all tests pass: `pytest tests/`
6. Commit your changes: `git commit -m 'Add my feature'`
7. Push to your fork: `git push origin feature/my-feature`
8. Create a Pull Request

## Code Style

### Python

- Follow PEP 8 guidelines
- Use type hints for all functions
- Write docstrings for all public functions
- Maximum line length: 100 characters

### TypeScript

- Follow ESLint configuration
- Use TypeScript strict mode
- Write JSDoc comments for public functions

## Testing

### Running Tests

```bash
# Backend tests
cd backend
pytest tests/ -v

# With coverage
pytest tests/ --cov=app --cov-report=html

# Specific test file
pytest tests/test_auth.py -v
```

### Writing Tests

- Write unit tests for services and utilities
- Write integration tests for API endpoints
- Use fixtures in `tests/conftest.py` for common setup
- Aim for >80% code coverage

## Pull Request Guidelines

### PR Title Format

```
[type]: description

Types:
- feat: New feature
- fix: Bug fix
- docs: Documentation changes
- style: Code style changes (formatting, etc.)
- refactor: Code refactoring
- test: Adding or updating tests
- chore: Maintenance tasks
```

### PR Description

Include:
- Description of changes
- Motivation for the change
- Related issues (if any)
- Screenshots for UI changes (if applicable)
- Testing performed

### Review Process

1. Automated checks must pass (CI/CD)
2. At least one maintainer approval required
3. All discussions must be resolved before merge

## Reporting Issues

When reporting bugs, please include:

- Python/Node.js version
- Operating system
- Steps to reproduce
- Expected behavior
- Actual behavior
- Error messages/logs

## Feature Requests

For feature requests:
- Describe the use case
- Explain why it would be valuable
- Suggest a possible implementation (if you have ideas)

## Questions

For questions:
- Check existing documentation first
- Search existing issues
- Create a discussion on GitHub

## License

By contributing, you agree that your contributions will be licensed under the MIT License.

## Code of Conduct

Be respectful, inclusive, and constructive. We reserve the right to remove any content or ban users who violate this policy.

## Recognition

Contributors will be recognized in the CONTRIBUTORS file and in release notes.

Thank you for contributing to CortexTrace!
