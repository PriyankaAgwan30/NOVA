const { spawn } = require('child_process');
const fs = require('fs');

const { checkOllama } = require('./serviceManager');

let runtimeProcess = null;

const sleep = ms =>
  new Promise(resolve => setTimeout(resolve, ms));

async function startRuntime() {
  const existing = await checkOllama();

  if (existing.available) {
    console.log('Using existing local Ollama runtime.');
    return existing;
  }

  const candidates = [
    '/usr/local/bin/ollama',
    '/opt/homebrew/bin/ollama',
  ];

  const executable = candidates.find(
    candidate => fs.existsSync(candidate)
  );

  if (!executable) {
    throw new Error(
      'Local Ollama runtime was not found.'
    );
  }

  const child = spawn(executable, ['serve'], {
    shell: false,

    env: {
      ...process.env,
      OLLAMA_HOST: '127.0.0.1:11434',
      OLLAMA_NO_CLOUD: '1',
    },

    stdio: ['ignore', 'pipe', 'pipe'],
  });

  runtimeProcess = child;

  child.stdout.on('data', data => {
    console.log(
      `[Ollama] ${data.toString().trim()}`
    );
  });

  child.stderr.on('data', data => {
    console.log(
      `[Ollama] ${data.toString().trim()}`
    );
  });

  child.on('error', error => {
    console.error(error.message);

    if (runtimeProcess === child) {
      runtimeProcess = null;
    }
  });

  child.on('exit', () => {
    if (runtimeProcess === child) {
      runtimeProcess = null;
    }
  });

  for (let attempt = 0; attempt < 60; attempt++) {
    if (runtimeProcess !== child) {
      throw new Error('Local AI runtime stopped.');
    }

    const status = await checkOllama();

    if (status.available) {
      return status;
    }

    await sleep(500);
  }

  throw new Error('Local AI runtime startup timed out.');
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
