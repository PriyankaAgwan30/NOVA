# A RAG-Enabled Small Language Model for a Fully Local, Privacy-First Cognitive Workspace

## Problem Statement

Nova is a privacy focused desktop workspace featuring an AI assistant. It focuses primarily on running on the users machine, using a small language model, and avoiding the use of cloud based AI services. This leaves the conversation history, document processing, memory, and computer automation in the domain of the user's machine.

The project has three end-to-end features:

1. Local Voice Interaction: Using Whisper.cpp to convert speech to text, a local language model processes it, and then Piper TTS converts it back to audio for playback

2. Local Retrieval Augmented Generation: Documents from the user are stored locally, and can be queried by the language model to generate responses without exposing the documents to a third party

3. Safe Computer Control: The AI workspace can perform specific pre-defined tasks on the user's machine through a layered permissions and safety system, avoiding direct access from the language model to the operating system

A local memory system, security system, logging system, and flexible software architecture support these three core features.
The implementation of multi-agent orchestration and productivity tools such as calendars and emails are features to be explored in future iterations of the software, and are not considered essential to the project's goals. This allows the project to remain focused on the development of a privacy focused workspace while still supporting the possibility of additional tools being added later.
The ultimate aim is not to bundle existing AI features together, but rather to build and test a privacy focused local desktop agent within the constraints of CPU and memory performance.

## Team Members

- GADEKAR HARSHAL CHANDRAKANT (PRN: 2124UDSM2007) — Team Lead
- AGWAN PRIYANKA KRUSHNA (PRN: 2124UDSF2010)
- SHINDE SUMIT GORAKSHANATH (PRN: 2124UDSM2018)
- PARJANE SIDDHANT VILAS (PRN: 2124UDSM2019)

## Guide

Dr.S.Satynarayn

## Department

Artificial Intelligence And Data Science

## Academic Year

2026-2027

## Technology Stack

We have used a combination of open-source tools, frameworks and AI models to develop Nova. While selecting these technologies, our main focus was on local processing, user privacy and running the application with limited hardware resources.

| Technology | Purpose |
|------------|---------|
| Python | Backend development and AI-related processing |
| FastAPI | Creating backend APIs and connecting different modules |
| React.js | Developing the user interface |
| Vite | Frontend development and building |
| JavaScript | Frontend logic and desktop application functionality |
| Electron.js | Running Nova as a desktop application |
| Ollama | Running and managing language models locally |
| Phi-3 Mini and Gemma 4 | Generating responses, understanding user queries and structured actions |
| Langauge Model Quantization (GGUF) | Reducing model size and memory requirements |
| Sentence Transformers | Generating embeddings for document retrieval |
| all-MiniLM-L6-v2 | Converting document text into vector embeddings |
| ChromaDB | Storing and retrieving document embeddings locally |
| PyPDF | Extracting text from PDF documents |
| Whisper.cpp | Converting the user's speech into text |
| Piper TTS | Converting generated text responses into speech |
| FFmpeg | Audio processing and format conversion |
| SQLite | Storing user-approved memories and other local information |
| AES-256 Encryption | Protecting local user data through encrypted storage on macOS |
| Pytest | Testing backend functionality |
| Git and GitHub | Version control and team collaboration |
| Visual Studio Code | Development and debugging |

We are also working on testing smaller and more efficient language models so that Nova can run on computers with different RAM and storage capacities without requiring high-end hardware.

## Steps to Run the Project

The following steps are for running Nova in the development environment. Currently, the desktop application and offline packaging are mainly being developed and tested on macOS with Apple Silicon.

### 1. Prerequisites

Make sure the following software is installed on your system:

- Python 3.11
- Node.js and npm
- Git
- Ollama
- Visual Studio Code (optional)

A system with at least 16 GB RAM is recommended for running the current development version comfortably. Sufficient storage space is also required for downloading the language models and other dependencies.

### 2. Clone the Repository

Clone the project repository from GitHub and open the project folder.

```bash
git clone <repository-url>
cd Nova-University
```

Replace `<repository-url>` with the URL of this GitHub repository.

### 3. Set Up the Python Environment

Create a virtual environment to keep the project dependencies separate from other Python applications.

```bash
python3.11 -m venv .venv
```

Activate the virtual environment on macOS or Linux:

```bash
source .venv/bin/activate
```

Install the required backend dependencies:

```bash
cd src/backend
pip install -r requirements.txt
cd ../..
```

### 4. Download the Language Models

Ollama is used to run the language models locally. Make sure the Ollama service is running before downloading the models.

```bash
ollama pull phi3:mini
ollama pull gemma4:latest
```

To check whether the models are downloaded successfully:

```bash
ollama list
```

Phi-3 Mini is currently used for general conversation and document-based question answering, while Gemma 4 is used for tasks that require more advanced instruction understanding and structured responses.

### 5. Set Up the Frontend

Navigate to the frontend directory and install the required Node.js dependencies.

```bash
cd src/frontend
npm install
npm run build
cd ../..
```

### 6. Set Up the Desktop Application

Navigate to the Electron directory and install its dependencies.

```bash
cd src/electron
npm install
```

Before launching the application, make sure the required local language models, embedding model, speech models and runtime files are available in their configured directories.

### 7. Run Nova

From the Electron directory, start the desktop application.

```bash
npm start
```

The desktop application manages the startup of the backend and the local AI runtime. Once the required services are ready, the Nova interface will open.

Users can interact with the AI assistant, upload PDF documents, ask questions related to their documents, use voice interaction and access supported computer assistance features.

### 8. Offline Usage

An internet connection is required during the initial development setup to download dependencies and AI models. Once the required resources are available locally, the main AI features are designed to work without an internet connection.

We are currently working on standalone installers that will include the required models, runtime and dependencies. This will allow users to install and use Nova without manually installing Python, Node.js or Ollama.

We are also working on three different editions of Nova:

- Nova Lite - For computers with 8 GB RAM.
- Nova Standard - For computers with 16 GB RAM.
- Nova Pro - For computers with 32 GB RAM or more.

These editions are currently under development and will be tested according to their hardware requirements before public release.
