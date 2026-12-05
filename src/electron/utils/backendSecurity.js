const crypto = require('crypto');

const backendToken = crypto.randomBytes(32).toString('hex');

function getBackendToken() {
  return backendToken;
}

module.exports = { getBackendToken };
