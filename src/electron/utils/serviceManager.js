const { stopManagedProcess } = require('./processShutdown');
const { loadEdition } = require('./editionManager');
const { getResourcePaths, validatePackagedResources } = require('./resourceManager');
const { getBackendToken } = require('./backendSecurity');
const { getActionToken } = require('./actionSecurity');
const { spawn } = require('child_process');
const fs = require('fs');
const path = require('path');
const os = require('os');
const net = require('net');

const BACKEND_HOST = '127.0.0.1';
const BACKEND_PORT = 8000;

const BACKEND_URL =
  `http://${BACKEND_HOST}:${BACKEND_PORT}`;

let backendProcess = null;

const sleep = (ms) =>
  new Promise(resolve => setTimeout(resolve, ms));

async function checkHealth() {
  try {
    const response = await fetch(
      `${BACKEND_URL}/health`,
      {
        signal: AbortSignal.timeout(2000),
        redirect: 'error',
        headers: {
          'X-Nova-Backend-Token': getBackendToken(),
        },
      }
    );

    if (!response.ok) return false;

    const data = await response.json();

    return (
      data.success === true &&
      data.data?.status === 'ok'
    );
  } catch {
    return false;
  }
}

function isPortAvailable() {
  return new Promise(resolve => {
    const server = net.createServer();

    server.once('error', () => {
      resolve(false);
    });

    server.listen(
      BACKEND_PORT,
      BACKEND_HOST,
      () => {
        server.close(() => resolve(true));
      }
    );
  });
}

async function waitForBackend() {
  for (let attempt = 0; attempt < 120; attempt++) {
    if (
      !backendProcess ||
      backendProcess.exitCode !== null ||
      backendProcess.signalCode !== null
    ) {
      throw new Error(
        'NOVA backend stopped during startup.'
      );
    }

    if (await checkHealth()) {
      return;
    }

    await sleep(500);
  }

  throw new Error(
    'NOVA backend startup timed out.'
  );
}

async function startBackend(storage) {
  if (backendProcess) {
    throw new Error(
      'Backend startup already requested.'
    );
  }

  if (!(await isPortAvailable())) {
    throw new Error(
      'Port 8000 is already occupied. ' +
      'Stop the manually running backend.'
    );
  }

  const resources = validatePackagedResources();
  const edition = loadEdition(resources);

  const python = resources.pythonExecutable;
  const backendDir = resources.backendDir;
  const frontendDir = resources.frontendDir;

  if (!storage?.dataDir || !storage?.modelsDir) {
    throw new Error('Encrypted storage is unavailable.');
  }

  const dataDir = storage.dataDir;

  if (!fs.existsSync(python)) {
    throw new Error(
      'NOVA Python environment was not found.'
    );
  }

  if (!fs.existsSync(
    path.join(frontendDir, 'index.html')
  )) {
    throw new Error(
      'NOVA frontend build was not found.'
    );
  }

  const dataInfo = fs.lstatSync(dataDir);
  const mountInfo = fs.statSync(path.dirname(dataDir));
  const vaultInfo = fs.statSync(
    path.dirname(path.dirname(dataDir))
  );

  if (
    !dataInfo.isDirectory() ||
    dataInfo.isSymbolicLink() ||
    dataInfo.dev !== mountInfo.dev ||
    mountInfo.dev === vaultInfo.dev
  ) {
    throw new Error('Encrypted storage is not mounted.');
  }

  fs.mkdirSync(path.join(dataDir, 'tmp'), {
    recursive: true,
    mode: 0o700,
  });

  const child = spawn(
    python,
    [
      '-m',
      'uvicorn',
      'app.main:app',
      '--host',
      BACKEND_HOST,
      '--port',
      String(BACKEND_PORT),
    ],
    {
      cwd: backendDir,

      env: {
        ...process.env,
        NOVA_ACTION_TOKEN: getActionToken(),
        NOVA_BACKEND_TOKEN: getBackendToken(),
        NOVA_DESKTOP_MODE: '1',
        NOVA_EDITION: edition.edition,
        NOVA_RAG_MODEL: edition.rag_model,
        NOVA_ACTION_MODEL: edition.action_model,
        MODEL_NAME: edition.default_model,
        CONTEXT_WINDOW: String(edition.context_window),
        OLLAMA_URL: 'http://127.0.0.1:11435',
        NOVA_DEDICATED_RUNTIME: '1',
        OLLAMA_NO_CLOUD: '1',
        NOVA_VAULT_ACTIVE: '1',
        RAG_DATA_DIR: dataDir,
        LOCAL_MODELS_DIR: resources.packaged
          ? resources.modelsDir
          : storage.modelsDir,
        NOVA_PACKAGED_MODE: resources.packaged ? '1' : '0',
        NOVA_SPEECH_BIN_DIR: resources.speechBinDir || '',
        PATH: resources.packaged
          ? '/usr/bin:/bin:/usr/sbin:/sbin'
          : process.env.PATH,
        PYTHONHOME: '',
        PYTHONPATH: '',
        PYTHONNOUSERSITE: '1',
        PYTHONDONTWRITEBYTECODE: '1',
        TMPDIR: path.join(dataDir, 'tmp'),
        NOVA_FRONTEND_DIR: frontendDir,
        NOVA_MEMORY_DB: path.join(
          dataDir,
          'memory.db'
        ),
        HF_HUB_OFFLINE: '1',
        TRANSFORMERS_OFFLINE: '1',
        HF_HUB_DISABLE_TELEMETRY: '1',
        ANONYMIZED_TELEMETRY: 'False',
        PYTHONUNBUFFERED: '1',
      },

      stdio: [
        'ignore',
        'pipe',
        'pipe',
      ],

      shell: false,
      detached: process.platform !== 'win32',
    }
  );

  backendProcess = child;

  child.stdout.on('data', data => {
    console.log(
      `[NOVA Backend] ${data.toString().trim()}`
    );
  });

  child.stderr.on('data', data => {
    console.error(
      `[NOVA Backend] ${data.toString().trim()}`
    );
  });

  child.on('error', error => {
    console.error(
      'Backend process error:',
      error.message
    );

    if (backendProcess === child) {
      backendProcess = null;
    }
  });

  child.on('exit', (code, signal) => {
    console.log(
      `Backend exited: ${code}, ${signal}`
    );

    if (backendProcess === child) {
      backendProcess = null;
    }
  });

  await waitForBackend();

  console.log('NOVA backend is ready.');

  return BACKEND_URL;
}

async function stopBackend() {
  await stopManagedProcess(backendProcess, 'Backend');
}

async function checkOllama() {
  try {
    const response = await fetch(
      'http://127.0.0.1:11435/api/tags',
      {
        signal: AbortSignal.timeout(3000),
        redirect: 'error',
      }
    );

    if (!response.ok) {
      return {
        available: false,
        models: [],
      };
    }

    const data = await response.json();

    return {
      available: true,
      models: (data.models || []).map(
        model => model.name
      ),
    };
  } catch {
    return {
      available: false,
      models: [],
    };
  }
}

module.exports = {
  BACKEND_URL,
  startBackend,
  stopBackend,
  checkHealth,
  checkOllama,
};
