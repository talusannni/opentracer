# Changelog

All notable changes to CortexTrace will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

### Added
- User self-registration endpoint
- API key authentication with O(1) lookup optimization
- Comprehensive authentication and API key test suites
- Database health check with real connectivity test
- Rate limiting middleware (production mode)
- Security headers middleware
- Request logging middleware

### Changed
- API key verification now uses indexed prefix lookup for O(1) performance
- Health endpoint now performs actual database connectivity check
- Authentication supports both JWT and API key tokens

### Fixed
- SQLAlchemy mapper initialization error
- API key scalability issue (O(n) to O(1) lookup)
- Hardcoded secrets in repository

### Security
- Added .gitignore to prevent committing secrets
- Created .env.example for configuration template
- Removed hardcoded secrets from repository

## [1.2.0] - 2024-06-05

### Added
- Multi-provider LLM cost tracking
- A/B testing framework
- Automated performance optimization suggestions
- TypeScript SDK
- Advanced filtering and search
- Cost aggregation and budgeting
- Webhook notifications
- Auto-instrumentation decorators

## [1.1.0] - 2024-03-15

### Added
- TypeScript SDK
- Advanced filtering and search
- Cost aggregation and budgeting
- Webhook notifications
- Auto-instrumentation decorators

## [1.0.0] - 2024-01-01

### Added
- Initial release
- Trace ingestion API
- Replay engine with dry-run mode
- Web dashboard
- Python SDK
- Side-effect protection
- JWT authentication
- API key management
- Real-time event ingestion
- Hierarchical span relationships
- Interactive trace timeline
- Token usage tracking
- Cost estimation
