# ADR 0005: Ed25519 Plugin Signature Verification

## Status

Accepted

## Date

2025-05-15

## Context

Chatwire discovers third-party plugins via importlib.metadata.entry_points(). Any installed Python package can register as a Chatwire integration. Without verification, a malicious or tampered package could intercept all iMessage traffic flowing through the bridge.

Simpler approaches like SHA-256 checksums verify integrity but not authenticity. They cannot distinguish an official plugin from a forgery. The project needs a lightweight signing scheme that plugin authors can use without a PKI infrastructure.

## Decision

Use Ed25519 (via the cryptography library) for plugin signature verification. Plugin authors sign their distribution with a private key. Chatwire ships a public key registry and verifies signatures at plugin load time (verify.py).

Unsigned plugins are rejected by default. The environment variable CHATWIRE_TRUST_UNSIGNED=1 bypasses verification for local development.

## Consequences

- Positive: Authentic provenance. Users can verify a plugin was signed by its declared author, not just that the bytes match a checksum.
- Positive: Ed25519 is fast, has small keys (32 bytes), and is widely supported. No CA or certificate chain needed.
- Positive: The bypass flag keeps the development workflow frictionless.
- Negative: Plugin authors must manage a signing key and include the signature in their distribution.
- Negative: Key rotation requires coordinating a new public key into the Chatwire registry.
