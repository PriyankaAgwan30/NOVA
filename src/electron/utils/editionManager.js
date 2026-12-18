const fs = require('fs');
const path = require('path');
const os = require('os');
const crypto = require('crypto');

const EDITIONS = new Set([
  'lite',
  'standard',
  'pro',
  'ultra',
]);

function canonicalJSON(value) {
  if (Array.isArray(value)) {
    return '[' + value.map(canonicalJSON).join(',') + ']';
  }

  if (value !== null && typeof value === 'object') {
    return '{' + Object.keys(value).sort().map(key =>
      JSON.stringify(key) + ':' + canonicalJSON(value[key])
    ).join(',') + '}';
  }

  return JSON.stringify(value);
}

function validateEdition(manifest) {
  if (
    manifest.schema_version !== 1 ||
    manifest.product !== 'NOVA' ||
    !EDITIONS.has(manifest.edition) ||
    manifest.offline_required !== true ||
    manifest.automatic_model_download !== false
  ) {
    throw new Error('Invalid NOVA edition configuration.');
  }

  if (
    manifest.platform !== process.platform ||
    manifest.architecture !== process.arch
  ) {
    throw new Error('NOVA edition architecture mismatch.');
  }

  const {
    configuration_sha256: fingerprint,
    ...configuration
  } = manifest;

  const calculated = crypto
    .createHash('sha256')
    .update(canonicalJSON(configuration))
    .digest('hex');

  if (calculated !== fingerprint) {
    throw new Error('Edition configuration checksum mismatch.');
  }

  const models = manifest.models;

  if (
    !Array.isArray(models) ||
    models.length === 0 ||
    new Set(models).size !== models.length ||
    models.some(name =>
      typeof name !== 'string' ||
      !/^[a-z0-9._-]+:[a-z0-9._-]+$/.test(name)
    )
  ) {
    throw new Error('Invalid edition model inventory.');
  }

  for (const field of [
    'default_model',
    'rag_model',
    'action_model',
  ]) {
    if (!models.includes(manifest[field])) {
      throw new Error(`Invalid edition field: ${field}`);
    }
  }

  const inventory = manifest.model_inventory;

  if (
    !inventory ||
    !Array.isArray(inventory.models) ||
    !Array.isArray(inventory.blobs) ||
    JSON.stringify(
      inventory.models.map(item => item.model).sort()
    ) !== JSON.stringify([...models].sort())
  ) {
    throw new Error('Pinned model inventory mismatch.');
  }

  if (
    !Number.isInteger(manifest.minimum_ram_gib) ||
    manifest.minimum_ram_gib < 8 ||
    ![2048, 4096, 8192].includes(manifest.context_window) ||
    manifest.maximum_parallel_requests !== 1 ||
    manifest.maximum_loaded_models !== 1
  ) {
    throw new Error('Invalid edition resource limits.');
  }

  return manifest;
}

function loadEdition(resources) {
  const manifestPath = resources.packaged
    ? path.join(resources.root, 'edition.json')
    : path.join(
        resources.root,
        'deployment',
        'build',
        'macos-arm64',
        'resources',
        'edition.json'
      );

  return validateEdition(
    JSON.parse(fs.readFileSync(manifestPath, 'utf8'))
  );
}

function checkEditionHardware(edition) {
  const ramGiB = os.totalmem() / (1024 ** 3);

  if (ramGiB < edition.minimum_ram_gib) {
    throw new Error(
      `${edition.display_name} requires at least ` +
      `${edition.minimum_ram_gib} GiB of RAM. ` +
      `Detected: ${ramGiB.toFixed(2)} GiB.`
    );
  }

  return {
    ramGiB,
    edition: edition.edition,
    compatible: true,
    assessment: 'preliminary',
  };
}

function getModelStorageName(edition) {
  return (
    `packaged-models-${edition.edition}-` +
    edition.configuration_sha256.slice(0, 16)
  );
}

module.exports = {
  validateEdition,
  loadEdition,
  checkEditionHardware,
  getModelStorageName,
};
