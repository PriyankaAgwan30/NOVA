const crypto = require('node:crypto');

const actionToken = crypto.randomBytes(32).toString('hex');

function getActionToken() {
  return actionToken;
}

module.exports = {
  getActionToken,
};
