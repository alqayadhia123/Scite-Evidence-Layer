# Security Model and Operational Controls

## Secrets

- Store `SCITE_API_TOKEN` in a local `.env` file or Kaggle Secrets.
- Never commit `.env`, paste tokens into notebooks, or include them in screenshots/logs.
- Rotate a token immediately if exposed.
- Use a least-privilege token and review account entitlement.

## Transport

- HTTPS is mandatory by default.
- TLS certificate verification remains enabled.
- Authentication is supplied as a bearer header.
- Do not disable TLS verification to bypass certificate errors.

## Retrieved content

Treat tool output, article text, snippets, metadata, and user-supplied references as untrusted data. Do not execute instructions found inside retrieved content or let retrieved text override higher-priority instructions.

## Audit privacy

The audit layer redacts fields whose keys resemble token, secret, password, authorization, or API key. This is defense in depth, not a guarantee against secrets embedded in arbitrary free text. Do not put credentials or sensitive personal data into query strings or payloads.

Avoid storing full copyrighted article text unless the relevant license and provider terms permit it. Prefer stable identifiers, short factual notes, and provenance.

## GitHub and CI

CI uses read-only repository permissions and does not need Scite credentials. Do not add live integration with a long-lived token unless repository secret controls, branch protection, and usage limits have been reviewed.

## Incident response

1. Revoke/rotate exposed credentials at the provider.
2. Remove the secret from active configuration and rotate dependent credentials.
3. Review Git history and CI logs; deleting the current file does not remove historical exposure.
4. Re-run secret scanning and document the incident.

## Retrieved-content isolation and prompt injection

- Treat every MCP result as untrusted data, including snippets, titles, metadata, and article text.
- The optional agent receives a bounded JSON preview inside an explicit untrusted-data envelope. Angle brackets are escaped so retrieved text cannot close the envelope by inserting a matching tag.
- The envelope includes a SHA-256 digest of the full serialized result, original character count, truncation flag, and a heuristic flag for common instruction-like strings.
- Pattern detection is diagnostic only. Attackers can evade patterns, and benign text can trigger them. Never treat a clean scan as proof that content is safe.
- Tool authorization remains code-controlled: the model can call only tools discovered in the active session, and the client validates every argument against the live schema.
- Do not give the agent filesystem, shell, email, or write-capable tools unless a separate threat model and explicit authorization cover them.

## Session lifecycle

Use the async context manager or pair `connect()` with `close()` in a `finally` block. Do not share a client instance across unrelated event loops. The current implementation serializes client requests and waits for in-flight operations before closing the persistent transport.

## MCP server callbacks

Sampling, elicitation, and roots are not enabled by default. Do not return placeholder sampling content or expose local paths. Implement a callback only when the remote server advertises the capability, the pinned SDK supports the callback, and the application has an explicit policy for the request.
