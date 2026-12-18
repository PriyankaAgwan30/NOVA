# NOVA Standalone Offline Installer

## Primary Target

- Platform: macOS
- Architecture: ARM64
- Edition: Standard
- Target RAM: 16 GiB
- Application version: 1.0.0

## Packaging Requirements

The finished installer must include:

- Electron desktop application
- Compiled React frontend
- Portable Python interpreter
- FastAPI backend and dependencies
- Local Ollama runtime
- Quantized language models
- FFmpeg executable and required libraries
- Whisper executable and required libraries
- Piper speech synthesis
- Local embedding model
- Third-party licenses
- Resource integrity manifests

## Security Requirements

- No mandatory post-install downloads.
- No separately installed development tools.
- Encrypted user storage outside the application bundle.
- Authenticated loopback backend.
- Dedicated local AI runtime.
- No bundled private user data or credentials.
- Resource integrity verification.
- Platform-appropriate signing.
- Clean-device offline validation.

## Build Strategy

Build macOS ARM64 Standard first.
Add other hardware editions after validation.
Build Windows x64 separately.

## Known Limitations

- Installer size has not been measured.
- Portable Python compatibility is not yet validated.
- Native library portability requires inspection.
- Redistribution licenses require review.
- Signing and notarization remain pending.
- OS-level network isolation remains unverified.
- Normal menu-based secure shutdown requires validation.
