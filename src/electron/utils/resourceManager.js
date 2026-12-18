const { app } = require('electron');
const fs = require('fs');
const path = require('path');

const PROJECT_ROOT = path.resolve(__dirname, '../../..');

function getResourcePaths() {
  const packaged = app.isPackaged;

  const root = packaged
    ? process.resourcesPath
    : PROJECT_ROOT;

  return {
    packaged,
    root,

    backendDir: packaged
      ? path.join(root, 'backend')
      : path.join(root, 'src', 'backend'),

    frontendDir: packaged
      ? path.join(root, 'frontend')
      : path.join(root, 'src', 'frontend', 'dist'),

    pythonExecutable: packaged
      ? path.join(root, 'python', 'bin', 'python3')
      : path.join(root, '.venv', 'bin', 'python'),

    ollamaExecutable: packaged
      ? path.join(root, 'runtime', 'ollama', 'ollama')
      : null,

    speechBinDir: packaged
      ? path.join(root, 'runtime', 'speech', 'bin')
      : null,

    modelsDir: packaged
      ? path.join(root, 'models')
      : null,

    ollamaSeedModelsDir: packaged
      ? path.join(root, 'models', 'ollama')
      : null,
  };
}

function validatePackagedResources() {
  const resources = getResourcePaths();

  if (!resources.packaged) {
    return resources;
  }

  const directories = [
    resources.backendDir,
    resources.frontendDir,
    resources.modelsDir,
    resources.ollamaSeedModelsDir,
    resources.speechBinDir,
  ];

  for (const directory of directories) {
    if (!fs.statSync(directory).isDirectory()) {
      throw new Error(
        `Invalid bundled directory: ${directory}`
      );
    }
  }

  const executables = [
    resources.pythonExecutable,
    resources.ollamaExecutable,
    path.join(resources.speechBinDir, 'ffmpeg'),
    path.join(resources.speechBinDir, 'whisper-cli'),
  ];

  for (const executable of executables) {
    fs.accessSync(executable, fs.constants.X_OK);
  }

  const requiredFiles = [
    path.join(resources.backendDir, 'app', 'main.py'),
    path.join(resources.frontendDir, 'index.html'),
    path.join(
      resources.modelsDir,
      'all-MiniLM-L6-v2',
      'model.safetensors'
    ),
    path.join(
      resources.modelsDir,
      'whisper',
      'ggml-small.bin'
    ),
    path.join(
      resources.modelsDir,
      'piper',
      'en_US-lessac-medium.onnx'
    ),
    path.join(
      resources.modelsDir,
      'piper',
      'en_US-lessac-medium.onnx.json'
    ),
  ];

  for (const file of requiredFiles) {
    if (!fs.statSync(file).isFile()) {
      throw new Error(
        `Invalid bundled resource: ${file}`
      );
    }
  }

  return resources;
}

module.exports = {
  getResourcePaths,
  validatePackagedResources,
};
