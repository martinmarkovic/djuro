/**
 * Page logic of the Jarvis desktop shell.
 *
 * This milestone only reports whether the backend can be reached. Engines
 * and the conversation are added by later milestones. No credential or other
 * secret is ever read here.
 */

import { createApiClient } from './api.js';

const CONNECTED_TEXT = 'Connected';
const NOT_CONNECTED_TEXT = 'Not connected';

/**
 * Find an element of the page, or fail loudly when the page lacks it.
 *
 * @param {string} id - Id of the element.
 * @returns {HTMLElement} The element.
 */
function requireElement(id) {
  const element = document.getElementById(id);
  if (!element) {
    throw new Error(`The page has no element "${id}".`);
  }
  return element;
}

/**
 * Show the result of the connection check in the status area.
 *
 * The start command is shown as help only while the backend is not connected.
 *
 * @param {{ region: HTMLElement, statusText: HTMLElement, helpText: HTMLElement }} statusArea
 *   The status area of the page and its parts.
 * @param {boolean} isConnected - Whether the backend answered the health call.
 */
function showConnectionState(statusArea, isConnected) {
  statusArea.region.dataset.state = isConnected ? 'connected' : 'not-connected';
  statusArea.statusText.textContent = isConnected ? CONNECTED_TEXT : NOT_CONNECTED_TEXT;
  statusArea.helpText.hidden = isConnected;
}

/**
 * Ask the backend whether it is serving and show the answer in the status area.
 *
 * @param {ReturnType<typeof createApiClient>} client - The backend API client.
 * @param {Parameters<typeof showConnectionState>[0]} statusArea - The status area.
 */
async function checkConnection(client, statusArea) {
  try {
    await client.getHealth();
    showConnectionState(statusArea, true);
  } catch (error) {
    console.error('The backend health check failed.', error);
    showConnectionState(statusArea, false);
  }
}

/** Set up the page once its content is loaded. */
function start() {
  const statusArea = {
    region: requireElement('connection'),
    statusText: requireElement('connection-status'),
    helpText: requireElement('connection-help'),
  };
  const client = createApiClient(window.fetch.bind(window));
  checkConnection(client, statusArea);
}

if (document.readyState === 'loading') {
  document.addEventListener('DOMContentLoaded', start, { once: true });
} else {
  start();
}
