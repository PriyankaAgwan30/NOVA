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

const ALLOWED_MODELS = new Set([
  'phi3:mini',
  'gemma4:latest',
]);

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

  const candidates = [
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

  if (!fs.existsSync(MODELS)) {
    throw new Error('Dedicated NOVA models not found.');
  }

  const env = {
    ...process.env,
    OLLAMA_HOST: `${HOST}:${PORT}`,
    OLLAMA_MODELS: MODELS,
    OLLAMA_NO_CLOUD: '1',
    OLLAMA_DEBUG: '0',
    OLLAMA_MAX_LOADED_MODELS: '1',
    OLLAMA_NUM_PARALLEL: '1',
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
          models.size !== ALLOWED_MODELS.size ||
          [...models].some(name => !ALLOWED_MODELS.has(name))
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
  const child = runtimeProcess;

  if (!child) return;

  if (
    child.exitCode !== null ||
    child.signalCode !== null
  ) return;

  await new Promise(resolve => {
    const timer = setTimeout(() => {
      child.kill('SIGKILL');
    }, 5000);

    child.once('exit', () => {
      clearTimeout(timer);
      resolve();
    });

    child.kill('SIGTERM');
  });
}

module.exports = {
  startRuntime,
  stopRuntime,
};