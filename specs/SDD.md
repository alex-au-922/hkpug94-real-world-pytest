# Software Design Document (SDD)

## 1. Overview
The `hkpug94-realworld-pytest` project demonstrates modern Python testing patterns.

## 2. Architecture
- **Client:** `GitHubClient` (Wraps `httpx`)
- **Entry:** `main.py` (CLI entry point)

## 3. Testing Strategy
- **Unit:** Mock external calls using `respx`.
- **Integration:** Record/Replay using `vcrpy`.
- **System:** DNS hijacking for end-to-end simulation (HookDNS).

## 4. Specs as Skills/Standard
Instead of relying on ephemeral videos (Loom), we define executable specifications in the `specs/standards/` directory. These serve as:
1. Documentation for humans.
2. Context for AI agents.
3. Truth for implementation.

## 5. Retry Logic
Dependency Injection allows us to inject configuration rather than hardcoding.
*   **Production:** Inject a Client with a Transport that handles retries.
*   **Testing:** Inject a Client with zero retries to speed up failure tests.
