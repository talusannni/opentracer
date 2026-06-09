# Security Policy

## Supported Versions

| Version | Supported |
|---------|-----------|
| 1.2.x   | ✅ Yes    |
| 1.1.x   | ✅ Yes    |
| 1.0.x   | ⚠️ Security fixes only |
| < 1.0   | ❌ No     |

## Reporting a Vulnerability

If you discover a security vulnerability, please do not create a public issue. Instead, send an email to security@cortextrace.com with:

- Description of the vulnerability
- Steps to reproduce
- Potential impact
- Suggested fix (if known)

We will respond within 48 hours and work with you to address the issue.

## Security Best Practices

### For Users

1. **Change Default Secrets**
   - Always change the default `SECRET_KEY` in production
   - Use strong, unique database passwords
   - Rotate API keys regularly

2. **Use HTTPS**
   - Deploy behind a reverse proxy with TLS
   - Enable HSTS headers
   - Use secure cookie settings

3. **Environment Variables**
   - Never commit `.env` files
   - Use `.env.example` as a template
   - Store secrets in secret management systems

4. **Rate Limiting**
   - Enable rate limiting in production
   - Configure appropriate limits for your use case
   - Monitor for abuse patterns

### For Developers

1. **Input Validation**
   - Always validate user input
   - Use Pydantic schemas for API validation
   - Sanitize data before database operations

2. **Authentication**
   - Use JWT tokens with proper expiration
   - Implement API key rotation
   - Revoke compromised tokens immediately

3. **Dependencies**
   - Keep dependencies updated
   - Review security advisories
   - Use `pip-audit` or `npm audit`

4. **Logging**
   - Never log sensitive data (passwords, API keys, tokens)
   - Use structured logging
   - Implement log rotation

## Known Security Considerations

### Current Implementation

- **JWT Algorithm**: Uses HS256 (symmetric). Consider upgrading to RS256 (asymmetric) for better security in production.
- **Password Hashing**: Uses pbkdf2_sha256 with proper salt.
- **API Keys**: Hashed using bcrypt before storage.
- **Rate Limiting**: Enabled in production mode with configurable limits.
- **CORS**: Configurable origins, credentials allowed.
- **Security Headers**: CSP, X-Frame-Options, X-Content-Type-Options, etc.

### Recommendations for Production

1. **Secret Management**
   - Use AWS Secrets Manager, HashiCorp Vault, or similar
   - Rotate secrets regularly
   - Implement secret scanning in CI/CD

2. **Database Security**
   - Use strong database credentials
   - Enable SSL/TLS for database connections
   - Implement database backups with encryption

3. **API Security**
   - Implement request signing for sensitive operations
   - Use API key scopes for fine-grained permissions
   - Implement IP whitelisting for admin endpoints

4. **Monitoring**
   - Set up security event logging
   - Monitor for authentication failures
   - Alert on suspicious patterns

## Vulnerability Disclosure Process

1. **Disclosure**: Send vulnerability details to security@cortextrace.com
2. **Acknowledgment**: We will acknowledge receipt within 48 hours
3. **Investigation**: We will investigate and assess severity
4. **Remediation**: We will develop a fix and coordinate disclosure
5. **Disclosure**: We will disclose publicly after fix is released

## Security Audits

CortexTrace undergoes regular security audits. Results are published after fixes are deployed.

## Contact

For security-related questions:
- Email: security@cortextrace.com
- PGP Key: Available on request
