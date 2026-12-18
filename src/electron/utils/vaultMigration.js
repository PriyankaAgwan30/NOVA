const fs = require('fs');
const path = require('path');
const crypto = require('crypto');

function manifest(root, excludeModels = false) {
  const entries = Object.create(null);

  function walk(directory, relative = '') {
    for (const name of fs.readdirSync(directory).sort()) {
      if (!relative && excludeModels && name === 'models') {
        continue;
      }

      const full = path.join(directory, name);
      const rel = path.join(relative, name);
      const info = fs.lstatSync(full);

      if (info.isSymbolicLink()) {
        throw new Error('Symbolic link found during migration.');
      }

      if (info.isDirectory()) {
        entries[rel] = 'directory';
        walk(full, rel);
      } else if (info.isFile() && info.nlink === 1) {
        entries[rel] = crypto
          .createHash('sha256')
          .update(fs.readFileSync(full))
          .digest('hex');
      } else {
        throw new Error('Unsupported migration entry.');
      }
    }
  }

  walk(root);

  return entries;
}

function migrateVaultData(legacyDir, dataDir) {
  const marker = path.join(dataDir, '.migration-complete');

  if (fs.existsSync(marker)) {
    return;
  }

  if (fs.readdirSync(dataDir).length !== 0) {
    throw new Error(
      'Incomplete encrypted migration. Original data preserved.'
    );
  }

  // A clean installation has no legacy data to migrate.
  if (!fs.existsSync(legacyDir)) {
    fs.writeFileSync(
      marker,
      JSON.stringify({
        version: 1,
        completed: true,
        freshInstallation: true,
        timestamp: new Date().toISOString(),
      }),
      {
        mode: 0o600,
        flag: 'wx',
      }
    );

    console.log('Fresh encrypted storage initialized.');
    return;
  }

  const legacyInfo = fs.lstatSync(legacyDir);

  if (
    !legacyInfo.isDirectory() ||
    legacyInfo.isSymbolicLink() ||
    legacyInfo.uid !== process.getuid()
  ) {
    throw new Error('Invalid legacy storage directory.');
  }

  const before = manifest(legacyDir, true);

  for (const name of fs.readdirSync(legacyDir)) {
    if (name === 'models') continue;

    fs.cpSync(
      path.join(legacyDir, name),
      path.join(dataDir, name),
      {
        recursive: true,
        errorOnExist: true,
        force: false,
      }
    );
  }

  const after = manifest(dataDir);
  const sourceAfter = manifest(legacyDir, true);

  if (
    JSON.stringify(before) !== JSON.stringify(after) ||
    JSON.stringify(before) !== JSON.stringify(sourceAfter)
  ) {
    throw new Error(
      'Encrypted migration verification failed.'
    );
  }

  fs.writeFileSync(
    marker,
    JSON.stringify({
      version: 1,
      completed: true,
      timestamp: new Date().toISOString(),
    }),
    {
      mode: 0o600,
      flag: 'wx',
    }
  );

  console.log('Encrypted data migration verified.');
}

module.exports = { migrateVaultData };
