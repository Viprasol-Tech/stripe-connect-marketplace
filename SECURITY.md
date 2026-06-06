# Security Policy

## Supported versions

The latest `0.1.x` release line receives security fixes.

## Reporting a vulnerability

Please report security issues privately to **support@viprasol.com**
(subject: `SECURITY — stripe-connect-marketplace`). Do **not** open a public
issue for vulnerabilities.

We aim to acknowledge reports within 3 business days and to provide a fix or
mitigation timeline after triage.

## Scope notes

This project is an **educational reference**. The bundled `FakeStripeConnect`
is for offline testing only and must never be used to process real payments.
Always use the official Stripe SDK and verify real webhook signatures in
production.
