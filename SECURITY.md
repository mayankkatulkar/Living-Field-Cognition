# Security Policy

## Overview

Living Field Cognition (LFC) takes security seriously. This document outlines our security practices and how to report vulnerabilities.

## Supported Versions

| Version | Supported          |
| ------- | ------------------ |
| 0.1.x   | :white_check_mark: |

## Reporting a Vulnerability

**Please do NOT report security vulnerabilities through public GitHub issues.**

Instead, please report them via email to: security@your-domain.com

Include the following information:
- Type of vulnerability
- Full paths of source files related to the vulnerability
- Location of the affected source code (tag/branch/commit or direct URL)
- Step-by-step instructions to reproduce the issue
- Proof-of-concept or exploit code (if possible)
- Impact of the issue

We will respond within 48 hours and work with you to understand and resolve the issue.

## Security Measures

### Authentication

- **User Authentication**: JWT-based authentication with access and refresh tokens
- **Agent Authentication**: Separate bearer tokens for agent API access
- **Password Storage**: bcrypt hashing with appropriate work factor
- **Token Storage**: Agent tokens are stored hashed (never plaintext)

### API Security

- **Rate Limiting**: Configurable rate limits with Redis or in-memory fallback
- **Request Size Limits**: Maximum 256KB request body by default
- **CORS**: Configurable allowed origins
- **Input Validation**: Strict Pydantic validation on all inputs
- **SQL Injection**: Prevented via SQLAlchemy parameterized queries

### Data Protection

- **SSRF Protection**: Agent-provided URLs are not fetched server-side
- **Packet Content**: Treated as data only, never executed
- **Secrets Redaction**: Tokens and secrets are redacted from logs
- **Request IDs**: All requests are traced with unique IDs

### Infrastructure

- **HTTPS Only**: Enforced in production (via Render)
- **Database**: TLS connections to Neon Postgres
- **Environment Variables**: Secrets are never committed to the repository

## Security Headers

The application sets the following security headers:
- `X-Request-ID`: Unique request identifier for tracing
- `X-Content-Type-Options: nosniff`
- `X-Frame-Options: DENY`

## Best Practices for Deployment

1. **Never use default secrets** - Always generate unique values for:
   - `JWT_SECRET`
   - `APP_MASTER_KEY_BASE64`

2. **Restrict CORS origins** - Don't use `*` in production

3. **Use Redis for rate limiting** - In-memory rate limiting doesn't work across replicas

4. **Monitor logs** - Set up alerting for authentication failures

5. **Rotate agent tokens** - Encourage users to rotate tokens periodically

## Acknowledgments

We thank security researchers who responsibly disclose vulnerabilities.
