const { recoverVault } = require('./vaultRecovery');
const { app, safeStorage } = require('electron');
const { spawn } = require('child_process');
const crypto = require('crypto');
const fs = require('fs');
const path = require('path');
const os = require('os');

const baseDir = path.join(
  os.homedir(),
  'Library',
  'Application Support'
);

const legacyDir = path.join(
  baseDir,
  app.isPackaged ? 'Nova-Desktop-Legacy' : 'Nova-Demo'
);

const vaultDir = path.join(
  baseDir,
  app.isPackaged ? 'Nova-Desktop-Vault' : 'Nova-Vault'
);
const imagePath = path.join(vaultDir, 'private.sparseimage');
const keyPath = path.join(vaultDir, 'volume.key');
const mountPath = path.join(vaultDir, 'mounted');

let mounted = false;

function runDiskUtility(args, password = null) {
  return new Promise((resolve, reject) => {
    const child = spawn('/usr/bin/hdiutil', args, {
      shell: false,
      stdio: ['pipe', 'pipe', 'pipe'],
    });

    let output = '';

    child.stdout.on('data', data => {
      output += data.toString();
    });

    child.stderr.resume();

    child.stdin.on('error', () => {});

    child.once('error', reject);

    child.once('close', code => {
      if (code === 0) {
        resolve(output);
      } else {
        reject(new Error(
          `Encrypted storage operation failed (${code}).`
        ));
      }
    });

    child.stdin.end(
      password === null ? undefined : `${password}\n`
    );
  });
}

function privateDirectory(directory) {
  fs.mkdirSync(directory, {
    recursive: true,
    mode: 0o700,
  });

  const info = fs.lstatSync(directory);

  if (
    !info.isDirectory() ||
    info.isSymbolicLink() ||
    info.uid !== process.getuid()
  ) {
    throw new Error('Invalid private storage directory.');
  }

  fs.chmodSync(directory, 0o700);
}

async function loadKey() {
  if (!(await safeStorage.isAsyncEncryptionAvailable())) {
    throw new Error('macOS Keychain encryption is unavailable.');
  }

  if (fs.existsSync(keyPath)) {
    const info = fs.lstatSync(keyPath);

    if (
      !info.isFile() ||
      info.isSymbolicLink() ||
      info.uid !== process.getuid() ||
      info.nlink !== 1 ||
      (info.mode & 0o077) !== 0
    ) {
      throw new Error('Invalid encryption key file.');
    }

    const encrypted = fs.readFileSync(keyPath);

    let decrypted = await safeStorage.decryptStringAsync(
      encrypted
    );

    if (decrypted.shouldReEncrypt) {
      decrypted = await safeStorage.decryptStringAsync(
        encrypted
      );
    }

    if (decrypted.shouldReEncrypt) {
      throw new Error(
        'Encryption credential rotation requires recovery.'
      );
    }

    const key = decrypted.result;

    if (!/^[a-f0-9]{64}$/.test(key)) {
      throw new Error('Invalid encryption credential.');
    }

    return key;
  }

  if (fs.existsSync(imagePath)) {
    throw new Error(
      'Encryption key missing. Existing vault preserved.'
    );
  }

  const key = crypto.randomBytes(32).toString('hex');

  fs.writeFileSync(
    keyPath,
    await safeStorage.encryptStringAsync(key),
    {
      mode: 0o600,
      flag: 'wx',
    }
  );

  return key;
}

async function openVault() {
  if (process.platform !== 'darwin') {
    throw new Error(
      'Encrypted storage currently requires macOS.'
    );
  }

  privateDirectory(vaultDir);

  fs.mkdirSync(mountPath, {
    recursive: true,
    mode: 0o700,
  });

  await recoverVault({
    vaultDir,
    imagePath,
    mountPath,
  });

  privateDirectory(mountPath);

  if (fs.readdirSync(mountPath).length !== 0) {
    throw new Error(
      'Vault mount directory is not empty. Recovery required.'
    );
  }

  if (
    fs.statSync(mountPath).dev !==
    fs.statSync(vaultDir).dev
  ) {
    throw new Error('Vault is already mounted.');
  }

  const key = await loadKey();

  if (!fs.existsSync(imagePath)) {
    await runDiskUtility([
      'create',
      '-size', '10g',
      '-fs', 'APFS',
      '-type', 'SPARSE',
      '-volname', 'NOVA-Private',
      '-encryption', 'AES-256',
      '-stdinpass',
      imagePath,
    ], key);
  }

  const imageInfo = fs.lstatSync(imagePath);

  if (
    !imageInfo.isFile() ||
    imageInfo.isSymbolicLink() ||
    imageInfo.uid !== process.getuid() ||
    imageInfo.nlink !== 1
  ) {
    throw new Error('Invalid encrypted volume file.');
  }

  fs.chmodSync(imagePath, 0o600);

  await runDiskUtility([
    'attach',
    '-stdinpass',
    '-nobrowse',
    '-owners', 'on',
    '-mountpoint', mountPath,
    imagePath,
  ], key);

  mounted = true;

  if (
    fs.statSync(mountPath).dev ===
    fs.statSync(vaultDir).dev
  ) {
    throw new Error('Encrypted volume mount verification failed.');
  }

  const dataDir = path.join(mountPath, 'data');

  privateDirectory(dataDir);

  return {
    dataDir,
    modelsDir: path.join(legacyDir, 'models'),
    legacyDir,
  };
}

async function closeVault() {
  if (!mounted) return;

  console.log('[NOVA Vault] Secure shutdown started.');

  let lastError;

  for (let attempt = 1; attempt <= 5; attempt++) {
    try {
      console.log(
        `[NOVA Vault] Detachment attempt ${attempt}/5`
      );

      await recoverVault({
        vaultDir,
        imagePath,
        mountPath,
      });

      const vault = fs.lstatSync(vaultDir);
      const mount = fs.lstatSync(mountPath);

      if (
        mount.dev !== vault.dev ||
        fs.readdirSync(mountPath).length !== 0
      ) {
        throw new Error(
          'Vault detachment verification failed.'
        );
      }

      mounted = false;

      console.log(
        '[NOVA Vault] Encrypted storage safely closed.'
      );

      return;
    } catch (error) {
      lastError = error;

      console.error(
        '[NOVA Vault] Detachment failed:',
        error.message
      );

      if (attempt < 5) {
        await new Promise(resolve =>
          setTimeout(resolve, 1000)
        );
      }
    }
  }

  throw lastError;
}

module.exports = {
  openVault,
  closeVault,
};
