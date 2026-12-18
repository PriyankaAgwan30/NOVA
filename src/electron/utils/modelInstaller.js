const fs = require('fs');
const fsp = fs.promises;
const path = require('path');
const crypto = require('crypto');

async function sha256(file) {
  const hash = crypto.createHash('sha256');

  for await (const chunk of fs.createReadStream(file)) {
    hash.update(chunk);
  }

  return hash.digest('hex');
}

async function verifyModels(directory, edition) {
  const verified = new Set();

  const pinnedBlobs = new Map(
    edition.model_inventory.blobs.map(
      item => [item.sha256, item]
    )
  );

  for (const model of edition.model_inventory.models) {
    const [name, tag] = model.model.split(':');

    const expectedPath =
      `manifests/registry.ollama.ai/library/${name}/${tag}`;

    if (
      model.manifest !== expectedPath ||
      !/^[a-f0-9]{64}$/.test(model.manifest_sha256)
    ) {
      throw new Error('Invalid pinned model manifest.');
    }

    const manifestPath = path.join(
      directory,
      expectedPath
    );

    const info = await fsp.lstat(manifestPath);

    if (!info.isFile() || info.isSymbolicLink()) {
      throw new Error('Invalid model manifest file.');
    }

    if (await sha256(manifestPath) !== model.manifest_sha256) {
      throw new Error('Model manifest checksum mismatch.');
    }

    const manifest = JSON.parse(
      await fsp.readFile(manifestPath, 'utf8')
    );

    const entries = [
      manifest.config,
      ...manifest.layers,
    ];

    for (const entry of entries) {
      if (!/^sha256:[a-f0-9]{64}$/.test(entry.digest)) {
        throw new Error('Invalid model digest.');
      }

      const pinned = pinnedBlobs.get(entry.digest.slice(7));

      if (
        !pinned ||
        pinned.size !== entry.size ||
        pinned.filename !== entry.digest.replace(':', '-')
      ) {
        throw new Error('Unexpected model blob.');
      }

      if (verified.has(entry.digest)) continue;

      const blob = path.join(
        directory,
        'blobs',
        entry.digest.replace(':', '-')
      );

      const info = await fsp.lstat(blob);

      if (
        !info.isFile() ||
        info.isSymbolicLink() ||
        info.size !== entry.size
      ) {
        throw new Error('Invalid model blob.');
      }

      if (
        await sha256(blob) !== entry.digest.slice(7)
      ) {
        throw new Error('Model integrity check failed.');
      }

      verified.add(entry.digest);
    }
  }

  if (verified.size !== pinnedBlobs.size) {
    throw new Error('Incomplete pinned model inventory.');
  }

  console.log(
    `[NOVA Models] Verified ${verified.size} model blobs.`
  );
}

async function preparePackagedModels(source, target, edition) {
  const parent = path.dirname(target);

  await fsp.mkdir(parent, {
    recursive: true,
    mode: 0o700,
  });

  const parentInfo = await fsp.lstat(parent);

  if (
    !parentInfo.isDirectory() ||
    parentInfo.isSymbolicLink() ||
    parentInfo.uid !== process.getuid()
  ) {
    throw new Error('Invalid model storage directory.');
  }

  await fsp.chmod(parent, 0o700);

  if (fs.existsSync(target)) {
    const info = await fsp.lstat(target);

    if (
      !info.isDirectory() ||
      info.isSymbolicLink() ||
      info.uid !== process.getuid()
    ) {
      throw new Error('Invalid installed model directory.');
    }

    if (!fs.existsSync(
      path.join(target, '.installation-complete')
    )) {
      throw new Error('Incomplete model installation.');
    }

    const markerPath = path.join(
      target,
      '.installation-complete'
    );

    const markerInfo = await fsp.lstat(markerPath);

    if (!markerInfo.isFile() || markerInfo.isSymbolicLink()) {
      throw new Error('Invalid model installation marker.');
    }

    const marker = JSON.parse(
      await fsp.readFile(markerPath, 'utf8')
    );

    if (
      marker.completed !== true ||
      marker.edition !== edition.edition ||
      marker.configuration_sha256 !== edition.configuration_sha256
    ) {
      throw new Error('Installed model configuration mismatch.');
    }

    console.log('[NOVA Models] Installed models available.');
    return;
  }

  const staging = await fsp.mkdtemp(
    path.join(parent, '.model-install-')
  );

  try {
    console.log('[NOVA Models] Initializing offline models.');

    for (const name of ['blobs', 'manifests']) {
      await fsp.cp(
        path.join(source, name),
        path.join(staging, name),
        {
          recursive: true,
          force: false,
          errorOnExist: true,
          mode: fs.constants.COPYFILE_FICLONE,
        }
      );
    }

    await verifyModels(staging, edition);

    await fsp.writeFile(
      path.join(staging, '.installation-complete'),
      JSON.stringify({
        version: 1,
        completed: true,
        edition: edition.edition,
        configuration_sha256: edition.configuration_sha256,
      }),
      {
        mode: 0o600,
        flag: 'wx',
      }
    );

    await fsp.rename(staging, target);

    console.log('[NOVA Models] Offline initialization completed.');
  } catch (error) {
    await fsp.rm(staging, {
      recursive: true,
      force: true,
    });

    throw error;
  }
}

async function prepareSharedModels(source, parent, edition) {
  if (process.platform !== 'darwin') {
    throw new Error('Shared model storage is not validated on this platform.');
  }

  source = await fsp.realpath(source);

  for (const name of ['blobs', 'manifests']) {
    const info = await fsp.lstat(path.join(source, name));

    if (!info.isDirectory() || info.isSymbolicLink()) {
      throw new Error('Invalid bundled model directory.');
    }
  }

  await verifyModels(source, edition);

  await fsp.mkdir(parent, {
    recursive: true,
    mode: 0o700,
  });

  const info = await fsp.lstat(parent);

  if (
    !info.isDirectory() ||
    info.isSymbolicLink() ||
    info.uid !== process.getuid()
  ) {
    throw new Error('Invalid shared model storage directory.');
  }

  await fsp.chmod(parent, 0o700);

  const target = await fsp.mkdtemp(
    path.join(parent, 'shared-models-')
  );

  try {
    for (const model of edition.model_inventory.models) {
      const destination = path.join(target, model.manifest);

      await fsp.mkdir(path.dirname(destination), {
        recursive: true,
        mode: 0o700,
      });

      await fsp.copyFile(
        path.join(source, model.manifest),
        destination,
        fs.constants.COPYFILE_EXCL
      );
    }

    await fsp.symlink(
      path.join(source, 'blobs'),
      path.join(target, 'blobs'),
      'dir'
    );

    await verifyModels(target, edition);

    console.log(
      '[NOVA Models] Shared model repository prepared.'
    );

    return target;
  } catch (error) {
    await fsp.rm(target, {
      recursive: true,
      force: true,
    });

    throw error;
  }
}

module.exports = {
  preparePackagedModels,
  prepareSharedModels,
};
