const { stopManagedProcess } = require('./processShutdown');
const {
  loadEdition,
  checkEditionHardware,
  getModelStorageName,
} = require('./editionManager');

const { validatePackagedResources } = require('./resourceManager');
const { spawn } = require('child_process');
const fs = require('fs');
const path = require('path');
const os = require('os');
const net = require('net');

const { checkOllama } = require('./serviceManager');

const HOST = '127.0.0.1';
const PORT = 11435;

const MODELS = path.join(
  os.homedir(),
  'Library',
  'Application Support',
  'Nova-Runtime',
  'models'
);

let runtimeProcess = null;

const sleep = ms =>
  new Promise(resolve => setTimeout(resolve, ms));

function isPortAvailable() {
  return new Promise(resolve => {
    const server = net.createServer();

    server.once('error', () => resolve(false));

    server.listen(PORT, HOST, () => {
      server.close(() => resolve(true));
    });
  });
}

async function startRuntime() {
  if (runtimeProcess) {
    throw new Error('NOVA runtime already started.');
  }

  if (!(await isPortAvailable())) {
    throw new Error('NOVA runtime port 11435 is occupied.');
  }

  const resources = validatePackagedResources();
  const edition = loadEdition(resources);

  checkEditionHardware(edition);

  const allowedModels = new Set(edition.models);

  console.log(`[NOVA Edition] ${edition.display_name}`);

  const candidates = resources.packaged
    ? [resources.ollamaExecutable]
    : [
        '/Applications/Ollama.app/Contents/Resources/ollama',
        '/opt/homebrew/bin/ollama',
        '/usr/local/bin/ollama',
      ];

  const executable = candidates.find(candidate => {
    try {
      fs.accessSync(candidate, fs.constants.X_OK);
      return true;
    } catch {
      return false;
    }
  });

  if (!executable) {
    throw new Error('Local Ollama executable not found.');
  }

  const modelsDir = resources.packaged
    ? path.join(
        os.homedir(),
        'Library',
        'Application Support',
        'Nova-Runtime',
        getModelStorageName(edition)
      )
    : MODELS;

  if (resources.packaged) {
    const { preparePackagedModels } = require('./modelInstaller');

    await preparePackagedModels(
      resources.ollamaSeedModelsDir,
      modelsDir,
      edition
    );
  }

  if (!fs.existsSync(modelsDir)) {
    throw new Error('Dedicated NOVA models not found.');
  }

  const env = {
    ...process.env,
    OLLAMA_HOST: `${HOST}:${PORT}`,
    OLLAMA_MODELS: modelsDir,
    OLLAMA_NO_CLOUD: '1',
    OLLAMA_DEBUG: '0',
    OLLAMA_MAX_LOADED_MODELS: String(edition.maximum_loaded_models),
    OLLAMA_NUM_PARALLEL: String(edition.maximum_parallel_requests),
  };

  for (const key of Object.keys(env)) {
    if (
      /^(http_proxy|https_proxy|all_proxy|no_proxy)$/i.test(key)
    ) {
      delete env[key];
    }
  }

  env.NO_PROXY = '127.0.0.1,localhost';

  const child = spawn(executable, ['serve'], {
    shell: false,
      detached: process.platform !== 'win32',
    env,
    stdio: ['ignore', 'pipe', 'pipe'],
  });

  runtimeProcess = child;

  child.stdout.on('data', data => {
    console.log(`[NOVA Runtime] ${data.toString().trim()}`);
  });

  child.stderr.on('data', data => {
    console.log(`[NOVA Runtime] ${data.toString().trim()}`);
  });

  child.on('error', error => {
    console.error('NOVA runtime error:', error.message);

    if (runtimeProcess === child) {
      runtimeProcess = null;
    }
  });

  child.on('exit', () => {
    if (runtimeProcess === child) {
      runtimeProcess = null;
    }
  });

  try {
    for (let attempt = 0; attempt < 60; attempt++) {
      if (runtimeProcess !== child) {
        throw new Error('NOVA runtime stopped.');
      }

      const status = await checkOllama();

      if (status.available) {
        const models = new Set(status.models);

        if (
          models.size !== allowedModels.size ||
          [...models].some(name => !allowedModels.has(name))
        ) {
          throw new Error('Unexpected NOVA model inventory.');
        }

        console.log('Dedicated NOVA runtime ready on port 11435.');
        console.log('Ollama cloud functionality disabled by configuration.');

        return status;
      }

      await sleep(500);
    }

    throw new Error('NOVA runtime startup timed out.');
  } catch (error) {
    await stopRuntime();
    throw error;
  }
}

async function stopRuntime() {
  await stopManagedProcess(runtimeProcess, 'Runtime');
}

module.exports = {
  startRuntime,
  stopRuntime,
};