
# Nova — Baseline Assessment Report

## 1. Project Overview

**Project Title:** Nova — A RAG-Enabled Small Language Model for a Fully Local, Privacy-First Cognitive Workspace

**University:** Sanjivani University

**Assessment Date:** 1 December 2026

**Assessment Phase:** Existing Code Inspection and Baseline Runtime Testing

### Objective

Develop a fully local AI workspace that supports:

- Local AI conversations
- Voice-based interaction
- Persistent and semantic memory
- Retrieval-Augmented Generation (RAG)
- Document processing and question answering
- Safe computer automation
- Privacy-first data processing
- Desktop application deployment

## 2. Development Environment

### Hardware

| Component | Specification |
|---|---|
| Device | MacBook Air |
| Processor | Apple M5 |
| Architecture | ARM64 |
| RAM | 16 GB |
| Operating System | macOS |
| IDE | Visual Studio Code |

### Software Environment

| Technology | Version |
|---|---|
| Python | 3.11.16 |
| Node.js | 24.17.0 |
| npm | 11.13.0 |
| Ollama | 0.40.19 |
| uv | 0.11.29 |
| FastAPI | 0.165.0 |
| Uvicorn | 0.55.0 |
| Pydantic | 2.14.4 |
| Pydantic Settings | 2.16.3 |
| pytest | 9.2.0 |
| HTTPX | 0.29.0 |
| Python Multipart | 0.0.34 |
| React | 18.3.1 |
| Vite | 5.4.21 |
| Axios | 1.18.1 |

## 3. Existing Project Architecture

Nova currently follows a modular architecture.

React Frontend
    |
FastAPI Backend
    |
    |-- LLM Service
    |     |-- Ollama Provider
    |
    |-- Memory Service
    |     |-- SQLite Storage
    |     |-- Semantic Memory Placeholder
    |
    |-- Speech Service
    |     |-- Whisper Provider Placeholder
    |     |-- Piper Provider Placeholder
    |
    |-- Configuration
    |-- Security
    |-- Logging

Electron Desktop Shell (Scaffold)

## 4. Project Directory Structure

    Nova/
    ├── backend/
    │   ├── app/
    │   │   ├── api/
    │   │   ├── core/
    │   │   ├── schemas/
    │   │   ├── services/
    │   │   └── main.py
    │   ├── tests/
    │   ├── logs/
    │   └── requirements.txt
    ├── frontend/
    │   ├── src/
    │   │   ├── components/
    │   │   ├── context/
    │   │   ├── hooks/
    │   │   ├── pages/
    │   │   └── services/
    │   ├── dist/
    │   └── package.json
    ├── electron/
    │   ├── main/
    │   ├── preload/
    │   └── ipc/
    ├── docs/
    │   └── BASELINE_REPORT.md
    └── README.md

## 5. Local Language Models

The following models are installed in Ollama.

| Model | Parameters | Quantization | Size |
|---|---|---|---|
| phi3:mini | 3.8B | Q4_0 | 2.2 GB |
| qwen3.6:latest | 36B | Q4_K_M | 23 GB |
| gemma4:latest | 8B | Q4_K_M | 9.6 GB |

### Selected Baseline Model

- Model: phi3:mini
- Parameters: 3.8 billion
- Quantization: Q4_0
- Runtime: Ollama
- Execution: Local

Phi-3 Mini was selected for baseline testing because of its smaller model size and suitability for initial testing on the available 16 GB RAM system.

Final model selection will depend on performance and accuracy evaluation.

## 6. Backend Configuration

| Parameter | Value |
|---|---|
| Backend Host | 127.0.0.1 |
| Backend Port | 8000 |
| Ollama URL | http://127.0.0.1:11434 |
| Default Model | phi3:mini |
| Configured Temperature | 0.2 |
| Configured Maximum Tokens | 512 |
| Timeout | 120 seconds |

Note: The existing Ollama provider requires correction to ensure temperature and maximum token settings are applied through the options object.

## 7. Backend API Verification

The backend was successfully started using Uvicorn.

Swagger documentation was accessible at:

http://127.0.0.1:8000/docs

A total of 17 API operations were identified.

### General Endpoints

- GET /
- GET /health
- GET /hello

### Chat Endpoints

- POST /chat
- GET /models
- POST /chat/stream

### Speech Endpoints

- POST /speech/transcribe
- POST /speech/synthesize
- POST /chat/voice

### Memory Endpoints

- GET /memory
- POST /memory
- PUT /memory/{memory_id}
- DELETE /memory/{memory_id}
- POST /memory/search
- POST /memory/forget
- POST /memory/clear
- GET /memory/statistics

Endpoint registration does not imply that every endpoint has been functionally verified.

## 8. Local Model Performance

### Test Prompt

Explain machine learning in three simple sentences.

### Direct Ollama API Test Results

| Metric | Observed Value |
|---|---|
| Model | phi3:mini |
| Prompt Tokens | 18 |
| Generated Tokens | 87 |
| Total Duration | 3.505 seconds |
| Model Loading Duration | 1.541 seconds |
| Prompt Evaluation Duration | 0.266 seconds |
| Generation Duration | 1.693 seconds |
| Generation Speed | Approximately 51.4 tokens/sec |
| Context Window Used | 4096 |
| Completion Status | Successful |

These measurements represent a single baseline request, not a comprehensive performance benchmark.

CPU utilization, RAM consumption, repeated-request latency and time to first token have not yet been benchmarked.

## 9. Chat Functionality

The following conversation pipeline was verified:

User Question
    |
React Frontend
    |
FastAPI Chat Endpoint
    |
LLM Service
    |
Ollama Provider
    |
Phi-3 Mini
    |
Generated Response
    |
React Chat Interface

### Verified Functionality

- Local model discovery
- User message submission
- FastAPI and Ollama communication
- Local AI response generation
- Response rendering in React
- Basic instruction following

### Current Limitations

- No persistent conversation history
- No verified follow-up context handling
- Frontend model selection does not control the backend model
- Streaming integration remains unverified
- Generation parameter handling requires correction
- Error responses and fallback handling require improvement

## 10. Memory Functionality

### Existing Storage

SQLite database:

    /tmp/nova_memory.db

Vector storage directory:

    /tmp/chroma_nova

An isolated SQLite database was used for manual memory testing.

### Memory Test Results

| Test | Result |
|---|---|
| Database initialization | Passed |
| SQLite database isolation | Passed |
| Memory creation | Passed |
| Memory retrieval | Passed |
| Memory update | Passed |
| Semantic search | Not functional |
| Memory deletion | Passed |
| Persistence after restart | Passed |

Total checks: 8

Passed: 7

Not functional: 1

SQLite memory persistence was verified by restarting the backend and retrieving the previously stored test record.

### Memory Limitations

- ChromaDB is not installed.
- Sentence Transformers is not installed.
- Current hash-based embeddings do not provide semantic similarity.
- Semantic search returns empty results.
- Storage is located in temporary directories.
- Memory encryption is not implemented.
- Profile and conversation vector IDs may collide.
- SQLite and vector deletion synchronization requires correction.
- Memory clearing confirmation requires enforcement.
- Automatic memory extraction requires consent and privacy controls.
- Memory relevance filtering requires improvement.

## 11. Automated Backend Testing

### Test Environment

- Python: 3.11.16
- pytest: 9.2.0
- Platform: macOS
- Separate SQLite database used for testing

### Results

| Test | Result |
|---|---|
| Chat endpoint structured response | Passed |
| Health endpoint success payload | Passed |
| Frontend CORS permission | Passed |
| Memory CRUD and search flow | Passed |
| Speech transcription response shape | Passed |
| Piper WAV byte generation | Passed |

### Test Summary

- Total Tests: 6
- Passed: 6
- Failed: 0
- Warnings: 1
- Execution Time: 1.29 seconds
- Test Pass Rate: 100%

### Identified Warning

Starlette TestClient reports a deprecation warning related to HTTPX.

### Testing Limitations

The existing tests primarily validate response structures and basic functionality.

Passing speech tests does not establish actual speech recognition or synthesis because the current providers use placeholders.

The memory search test does not establish semantic retrieval accuracy.

The chat test may pass even when the backend returns a fallback response.

Additional unit, integration, security and evaluation tests are required.

## 12. Frontend Verification

### Development Server

| Parameter | Value |
|---|---|
| Framework | React |
| Build Tool | Vite |
| Frontend Port | 3000 |
| Startup Time | 861 ms |
| Startup Status | Successful |

### Verified Features

- Memory Dashboard rendering
- Stored memory retrieval and display
- Memory search interaction
- Chat interface rendering
- Installed model listing
- User message submission
- AI-generated response display

### Frontend Limitations

- Permanent page navigation is not implemented.
- Memory search does not return relevant results.
- Empty search results lack a proper message.
- Voice recording is a placeholder.
- Voice settings are not connected to backend configuration.
- Document management interface is not implemented.
- Chat history is not persistent.
- API timeout and error handling require improvement.

App.jsx was temporarily changed to render HomePage instead of MemoryPage for chat integration testing.

The original file was backed up as App.jsx.baseline-backup.

## 13. Frontend Production Build

| Metric | Result |
|---|---|
| Build Status | Successful |
| Build Time | 901 ms |
| Modules Transformed | 1363 |
| JavaScript Bundle | 958.99 kB |
| Gzipped JavaScript | 333.12 kB |
| HTML File | 0.32 kB |
| Build Directory Disk Usage | 944K |

### Build Warnings

- Vite CommonJS API deprecation
- JavaScript chunk size exceeds 500 kB

### Future Improvements

- Modernize Vite configuration.
- Implement code splitting.
- Optimize syntax highlighting dependencies.
- Verify production runtime behavior.
- Configure Electron-compatible asset paths.

## 14. Voice Functionality Assessment

### Whisper Provider

The current provider returns placeholder transcription text.

Actual speech-to-text inference is not implemented.

### Piper Provider

The current provider generates synthetic sine-wave WAV audio.

Actual text-to-speech synthesis is not implemented.

### Required Improvements

- Integrate Whisper.cpp.
- Integrate Piper TTS.
- Implement microphone recording.
- Implement multipart audio uploads.
- Validate audio formats and file sizes.
- Secure temporary audio file handling.
- Implement audio playback and cleanup.
- Measure speech recognition accuracy and latency.

## 15. RAG Functionality Assessment

Status: Not implemented.

### Required Components

- Document upload
- Document validation
- Text extraction
- Text cleaning
- Document chunking
- Local embedding generation
- ChromaDB vector storage
- Semantic document retrieval
- Context construction
- Local language model integration
- Source citations
- Document deletion and index synchronization
- RAG evaluation

The RAG pipeline must operate locally without requiring external AI APIs.

Retrieved documents must be treated as untrusted data.

## 16. Safe Computer Automation

Status: Not implemented.

### Required Components

- Supported action registry
- Structured action proposals
- Input validation
- Action allowlisting
- Risk classification
- Permission management
- User confirmation
- Controlled execution
- Audit logging

The language model must not receive unrestricted shell execution or arbitrary code execution capabilities.

## 17. Electron Desktop Application

Status: Initial scaffold available.

### Existing Components

- Electron main process
- BrowserWindow configuration
- Preload script
- Basic IPC handler
- Context isolation
- Renderer sandbox configuration

### Required Improvements

- Electron dependency configuration
- IPC registration
- Backend process management
- Production frontend loading
- Content Security Policy
- Secure IPC communication
- External navigation restrictions
- Application packaging
- Graceful shutdown
- macOS desktop distribution

Electron execution and packaging have not yet been verified.

## 18. Security and Privacy Assessment

### Existing Foundations

- Local model execution
- SQLite-based local storage
- Loopback backend binding during testing
- Frontend CORS configuration
- Basic application logging
- Electron context isolation configuration

### Identified Risks

- Default backend host configuration permits broader binding.
- Local storage permissions require review.
- Sensitive information may appear in logs or error responses.
- Audio upload paths require secure handling.
- Memory extraction lacks sufficient consent controls.
- External service URLs require validation.
- Prompt injection protection is not implemented.
- Authentication and authorization require assessment.
- Offline network isolation has not been verified.

Local execution alone does not establish complete privacy or security.

## 19. Overall Feature Readiness

| Feature | Current Status |
|---|---|
| FastAPI Backend | Working |
| React Frontend | Working |
| Local LLM Generation | Working |
| Basic Chat Interface | Working |
| SQLite Memory | Working |
| Memory Persistence | Working |
| Semantic Memory | Not Functional |
| Dynamic Model Switching | Incomplete |
| Conversation History | Incomplete |
| Page Navigation | Incomplete |
| Streaming Integration | Unverified |
| Whisper STT | Placeholder |
| Piper TTS | Placeholder |
| Local RAG | Not Implemented |
| Safe Computer Automation | Not Implemented |
| Electron Desktop App | Scaffold |
| Security Hardening | Incomplete |
| Offline Privacy Verification | Pending |
| Production Packaging | Pending |

## 20. Changes Made During Baseline Testing

1. Recreated the Python virtual environment using Python 3.11.
2. Installed existing backend dependencies.
3. Added python-multipart to backend requirements.
4. Updated the default Ollama model to phi3:mini.
5. Updated baseline generation configuration.
6. Used explicit loopback binding for backend startup.
7. Created isolated SQLite databases for testing.
8. Temporarily enabled HomePage in App.jsx.
9. Created a backup of the original App.jsx.
10. Generated the frontend production build.
11. Created the baseline assessment report.

No major feature implementation was performed during baseline testing.

## 21. Development Roadmap

### Phase 0 — Existing Code and Environment Inspection

Status: Completed.

### Phase 1 — Baseline Runtime Testing

Status: Runtime checks completed. Documentation verification pending.

### Phase 2 — University GitHub Repository Integration

- Preserve existing repository history.
- Review university repository structure.
- Configure Git integration.
- Establish appropriate ignore rules.
- Protect local data and environment files.
- Organize project source code.

### Phase 3 — Detailed Development Planning

- Define final architecture.
- Establish module responsibilities.
- Define API contracts.
- Select local models and embedding models.
- Define storage architecture.
- Establish evaluation methodology.

### Phase 4 — Core Feature Implementation

- Improve conversational engine.
- Implement semantic memory.
- Implement local RAG.
- Integrate real speech recognition and synthesis.
- Implement safe computer automation.
- Improve frontend navigation and functionality.

### Phase 5 — Security, Testing and Evaluation

- Privacy and security hardening
- Prompt injection testing
- RAG accuracy evaluation
- Memory recall evaluation
- Speech accuracy evaluation
- Automation safety testing
- Performance benchmarking
- Offline verification

### Phase 6 — Desktop Packaging and Deployment

- Electron integration
- Backend lifecycle management
- Application packaging
- Installation testing
- User documentation
- Final project demonstration

## 22. Conclusion

The baseline assessment confirms that Nova has a functional foundation consisting of a React frontend, FastAPI backend, local Ollama language model and persistent SQLite memory.

Basic AI conversations and memory CRUD operations have been verified successfully.

All six existing automated backend tests passed, and the frontend production build completed successfully.

However, semantic memory, actual voice processing, local RAG, safe computer automation, security hardening and desktop packaging require further development.

This report establishes the initial technical baseline against which future implementation and evaluation results will be compared.
