
const fs = require('fs');
const net = require('net');
const path = require('path');
const { execFile, spawn } = require('child_process');
const { promisify } = require('util');

const execute = promisify(execFile);

async function inspectImages() {
  const { stdout } = await execute(
    '/usr/bin/hdiutil',
    ['info', '-plist'],
    {
      timeout: 15000,
      maxBuffer: 4 * 1024 * 1024,
      encoding: 'buffer',
    }
  );

  return new Promise((resolve, reject) => {
    const child = spawn(
      '/usr/bin/plutil',
      ['-convert', 'json', '-o', '-', '-'],
      { stdio: ['pipe', 'pipe', 'pipe'] }
    );

    let output = '';

    const timer = setTimeout(() => {
      child.kill();
      reject(new Error('Disk inspection timed out.'));
    }, 15000);

    child.stdout.on('data', data => {
      output += data.toString();

      if (output.length > 4 * 1024 * 1024) {
        child.kill();
        reject(new Error('Disk information too large.'));
      }
    });

    child.stderr.resume();

    child.on('error', error => {
      clearTimeout(timer);
      reject(error);
    });

    child.stdin.on('error', error => {
      clearTimeout(timer);
      reject(error);
    });

    child.on('close', code => {
      clearTimeout(timer);

      if (code !== 0) {
        reject(new Error('Disk inspection failed.'));
        return;
      }

      try {
        const parsed = JSON.parse(output);

        if (!Array.isArray(parsed.images)) {
          throw new Error('Invalid disk information.');
        }

        resolve(parsed.images);
      } catch (error) {
        reject(error);
      }
    });

    child.stdin.end(stdout);
  });
}

function portAvailable(port) {
  return new Promise(resolve => {
    const server = net.createServer();

    server.once('error', () => resolve(false));

    server.listen(
      {
        host: '127.0.0.1',
        port,
        exclusive: true,
      },
      () => server.close(() => resolve(true))
    );
  });
}

function directoryInfo(location) {
  const info = fs.lstatSync(location);

  if (
    !info.isDirectory() ||
    info.isSymbolicLink() ||
    info.uid !== process.getuid() ||
    fs.realpathSync(location) !== path.resolve(location)
  ) {
    throw new Error('Unsafe vault directory.');
  }

  return info;
}

async function recoverVault({
  vaultDir,
  imagePath,
  mountPath,
}) {
  const vault = directoryInfo(vaultDir);
  const mount = directoryInfo(mountPath);

  if (
    !(await portAvailable(8000)) ||
    !(await portAvailable(11435))
  ) {
    throw new Error(
      'NOVA services are still active.'
    );
  }

  const images = await inspectImages();

  const attached = images.filter(image =>
    image['image-path'] === imagePath
  );

  const mounts = images.flatMap(image =>
    (image['system-entities'] || [])
      .filter(entity =>
        entity['mount-point'] === mountPath
      )
      .map(entity => ({ image, entity }))
  );

  if (mount.dev === vault.dev) {
    if (attached.length || mounts.length) {
      throw new Error(
        'Unexpected vault attachment state.'
      );
    }

    if (fs.readdirSync(mountPath).length !== 0) {
      throw new Error(
        'Unmounted vault directory contains files. ' +
        'Manual recovery required.'
      );
    }

    return false;
  }

  const info = fs.lstatSync(imagePath);

  if (
    !info.isFile() ||
    info.isSymbolicLink() ||
    info.uid !== process.getuid() ||
    info.nlink !== 1 ||
    fs.realpathSync(imagePath) !== path.resolve(imagePath)
  ) {
    throw new Error('Unsafe vault image.');
  }

  if (
    attached.length !== 1 ||
    mounts.length !== 1 ||
    mounts[0].image !== attached[0]
  ) {
    throw new Error(
      'Vault mount identity could not be verified.'
    );
  }

  const image = attached[0];

  if (
    image['image-encrypted'] !== true ||
    image['owner-uid'] !== process.getuid()
  ) {
    throw new Error(
      'Vault encryption or ownership could not be verified.'
    );
  }

  const mountPoints = (
    image['system-entities'] || []
  ).filter(entity => entity['mount-point']);

  if (
    mountPoints.length !== 1 ||
    mountPoints[0]['mount-point'] !== mountPath ||
    image['shadow-path'] ||
    !/^\/dev\/disk\d+s\d+$/.test(
      mounts[0].entity['dev-entry'] || ''
    )
  ) {
    throw new Error(
      'Unexpected vault volume configuration.'
    );
  }

  console.log('Verified existing NOVA vault mount.');

  await execute(
    '/usr/bin/hdiutil',
    ['detach', mountPath],
    { timeout: 30000 }
  );

  const after = directoryInfo(mountPath);
  const remaining = await inspectImages();

  if (
    after.dev !== vault.dev ||
    fs.readdirSync(mountPath).length !== 0 ||
    remaining.some(image =>
      image['image-path'] === imagePath ||
      (image['system-entities'] || []).some(
        entity => entity['mount-point'] === mountPath
      )
    )
  ) {
    throw new Error(
      'Vault recovery could not be confirmed.'
    );
  }

  console.log('Existing NOVA vault safely detached.');

  return true;
}

module.exports = { recoverVault };
