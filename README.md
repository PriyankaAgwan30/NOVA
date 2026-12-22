# NOVA — A Private, Local AI Desktop Assistant

NOVA is a local AI-powered desktop workspace designed to help users work with AI while keeping their data on their own computers.

The main idea behind NOVA is simple: **your data should stay on your device, and your AI assistant should work without depending on cloud-based AI services.**

NOVA uses small language models that can run locally, along with tools for voice interaction, document understanding, memory and safe computer assistance.

The project focuses on privacy, offline usage, performance and making AI useful on everyday computers without requiring expensive hardware.

## What is NOVA?

NOVA is being developed as a desktop AI assistant with three main features:

### 1. Local Voice Interaction

NOVA supports voice-based interaction using locally running speech models.

- Whisper.cpp converts spoken audio into text.
- A local language model processes the user's request and generates a response.
- Piper TTS converts the response into speech.
- FFmpeg supports audio processing and format conversion.

The voice pipeline is designed to work locally without sending audio to external AI services.

### 2. Local Document Understanding (RAG)

NOVA includes a Retrieval-Augmented Generation (RAG) system that allows users to ask questions about their documents.

- Users can upload PDF documents.
- PyPDF extracts text from the documents.
- Sentence Transformers converts text into vector embeddings.
- ChromaDB stores document embeddings locally.
- The retrieval system finds relevant document sections.
- A local language model generates answers using the retrieved information.

The goal is to provide useful, document-based answers while keeping personal files and document content on the user's machine.

### 3. Safe Computer Assistance

NOVA is designed to perform selected tasks on the user's computer through a controlled permission system.

Instead of allowing the language model to directly control the operating system, NOVA uses predefined actions and safety checks.

This approach helps reduce the risk of unwanted or unsafe computer operations.

## Other Supporting Features

Along with the three main features, NOVA includes supporting systems:

- **Local Memory:** Stores user-approved information and useful conversation context.
- **Privacy and Security:** Keeps AI processing local and protects sensitive information.
- **Logging:** Helps track application activity and identify problems.
- **Modular Architecture:** Makes it easier to add or improve features.
- **Local Model Management:** Supports running and managing different language models through Ollama.

Multi-agent orchestration, email management and calendar integration are possible future improvements rather than core requirements of the current project.

## Technology Stack

NOVA uses a combination of open-source tools and technologies.

| Technology | Purpose |
|---|---|
| Python 3.11 | Backend development and AI processing |
| FastAPI | Backend APIs |
| React.js | User interface |
| Vite | Frontend development and build |
| JavaScript | Frontend and desktop application logic |
| Electron.js | Desktop application |
| Ollama | Running language models locally |
| Phi-3 Mini | Local language model |
| Gemma 4 | Model evaluation and advanced instruction tasks |
| GGUF / Quantization | Reducing model size and memory usage |
| Sentence Transformers | Generating text embeddings |
| all-MiniLM-L6-v2 | Document embedding model |
| ChromaDB | Local vector database |
| PyPDF | PDF text extraction |
| Whisper.cpp | Speech-to-text |
| Piper TTS | Text-to-speech |
| FFmpeg | Audio processing |
| SQLite | Local data and memory storage |
| AES-256 | Data encryption |
| Pytest | Backend testing |
| Git and GitHub | Version control |
| Visual Studio Code | Development and debugging |

The project also includes experiments with smaller language models to understand how well they perform on computers with limited RAM and CPU resources.

## How NOVA Works

The overall system follows a modular architecture.

```text
                 NOVA DESKTOP APPLICATION
                          |
                    Electron + React
                          |
                     FastAPI Backend
                          |
             +------------+------------+
             |            |            |
         Voice System   RAG System   Computer
             |            |          Assistance
         Whisper.cpp   PDF Reader       |
             |            |       Permission
         Local LLM     Embeddings       |
             |            |       Safety Checks
         Piper TTS     ChromaDB         |
             |            |       Approved Actions
             +------------+------------+
                          |
                    Local Memory
                          |
                  Privacy & Security
```

The different modules communicate through the backend, while local AI models handle the main language-processing tasks.

## Running NOVA Locally

The following instructions are for running the development version on macOS.

### Prerequisites

Install the following tools:

- Python 3.11
- Node.js and npm
- Git
- Ollama
- Visual Studio Code (optional)

A computer with at least 16 GB RAM is recommended for the current development setup.

### 1. Clone the Repository

```bash
git clone https://github.com/PriyankaAgwan30/NOVA.git
cd NOVA
```

### 2. Set Up the Python Environment

Create a virtual environment:

```bash
python3.11 -m venv .venv
```

Activate it:

```bash
source .venv/bin/activate
```

Install the backend dependencies:

```bash
cd src/backend
pip install -r requirements.txt
cd ../..
```

### 3. Set Up Ollama and Language Models

Install Ollama and make sure its local service is running.

Download the required models:

```bash
ollama pull phi3:mini
ollama pull gemma4:latest
```

Check the installed models:

```bash
ollama list
```

The exact models used by each NOVA module depend on the current configuration. Check the project configuration if a different model is selected.

### 4. Set Up the Frontend

Install the frontend dependencies and build the application:

```bash
cd src/frontend
npm install
npm run build
cd ../..
```

### 5. Set Up Electron

Install the desktop application dependencies:

```bash
cd src/electron
npm install
```

Make sure the required local models, speech resources, embedding model and runtime files are available in their configured locations.

### 6. Start NOVA

From the Electron directory, run:

```bash
npm start
```

Electron starts the desktop application and manages the local backend and AI runtime.

Once the required services are ready, the NOVA interface should open.

## Privacy and Offline Usage

Privacy is one of the main goals of NOVA.

The application is designed to process conversations, documents and voice interactions locally using installed models and services.

Some important points:

- Conversations can be processed using local language models.
- Document retrieval uses a local vector database.
- Voice processing uses locally running speech tools.
- Personal information can be stored locally.
- The application is designed to avoid cloud-based AI processing.

An internet connection is needed during the initial setup to download dependencies, models and other required resources.

After everything is installed, the main local AI features are intended to work without an internet connection.

Features that depend on external services, such as sending emails or synchronising online calendars, would still require internet access.

## Hardware and Model Performance

NOVA is being developed with different hardware capabilities in mind.

Smaller models are useful for computers with limited memory, while larger models may provide better responses but require more resources.

The current development work includes:

- Testing language models with different parameter sizes.
- Measuring response time on CPU-based systems.
- Comparing answer quality.
- Checking memory usage.
- Testing document retrieval accuracy.
- Improving performance on systems without dedicated GPUs.

### Planned Editions

| Edition | Target RAM | Focus |
|---|---:|---|
| NOVA Lite | 8 GB | Lightweight local assistance |
| NOVA Standard | 16 GB | Everyday AI tasks |
| NOVA Pro | 32 GB or more | More demanding local AI tasks |

These are planned hardware targets and are still subject to testing and optimisation.

## Current Development Focus

NOVA is actively being developed and improved.

Current areas of work include:

- Improving RAG reliability and document retrieval accuracy.
- Testing small language models.
- Improving response speed.
- Strengthening privacy and security.
- Testing voice interaction.
- Improving safe computer actions.
- Testing offline operation.
- Preparing standalone desktop packaging.

The project is being developed step by step, with a focus on making each feature reliable before expanding the system.

## Future Improvements

Some features planned for future development include:

- Better local memory and personalisation.
- Improved multi-agent task coordination.
- More advanced computer assistance.
- Local email drafting and calendar management.
- Improved model selection based on available hardware.
- Standalone installers with bundled dependencies and models.
- Better performance on low-resource computers.

## Project Structure

```text
NOVA/
│
├── deployment/
│   ├── config/
│   ├── benchmarks/
│   └── ...
│
├── docs/
├── presentation/
├── references/
├── reports/
├── screenshots/
│
├── src/
│   ├── backend/
│   ├── electron/
│   └── frontend/
│
├── tests/
├── .gitignore
└── README.md
```

The repository is organised into separate areas for backend services, frontend development, desktop integration, deployment, testing and documentation.

## Why I Am Building NOVA

I wanted to explore whether a useful AI desktop assistant could run directly on a personal computer without depending on cloud AI platforms.

NOVA is my attempt to bring together local language models, voice interaction, document understanding and controlled computer assistance in one desktop application.

The focus is not just on making AI work, but also on understanding its performance, limitations, privacy requirements and behaviour on everyday hardware.

**The goal is to build an AI workspace that is useful, private, practical and runs locally.**
