/**
 * Page logic of the Jarvis desktop shell.
 *
 * The page reports whether the backend can be reached and, when it can,
 * lists the engines it offers with their availability. The engine a request
 * must be sent to is kept in `state.selectedEngineId`; the conversation that
 * uses it is added by a later milestone. No credential or other secret is
 * ever read here.
 */

import { createApiClient } from './api.js';

const CONNECTED_TEXT = 'Connected';
const NOT_CONNECTED_TEXT = 'Not connected';
const NO_ENGINE_TEXT = 'No engine available';
const ENGINE_SELECTOR_ID = 'engine-selector';

/**
 * One engine, as the engine list of the backend describes it.
 *
 * @typedef {object} Engine
 * @property {string} id - What a request names as the engine to use.
 * @property {string} provider
 * @property {string} model
 * @property {string} location
 * @property {{ state: string, detail: string | null }} availability - `detail`
 *   says why the state is not `available` and is `null` when it is.
 */

/**
 * The parts of the engine panel, which the page fills.
 *
 * @typedef {object} EnginePanel
 * @property {HTMLElement} selectorHost - Where the selector of the engines is placed.
 * @property {HTMLElement} list - One line per engine.
 * @property {HTMLElement} error - The message of a failed call for the engines.
 */

/**
 * What the page remembers between events.
 *
 * @typedef {object} PageState
 * @property {string | null} selectedEngineId - The engine a request is sent
 *   to. The list of engines sets it to the first available engine, or to
 *   `null` when there is none, and the selector sets it to the user's choice.
 */

/** @type {PageState} */
const state = {
  selectedEngineId: null,
};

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
 * @returns {Promise<boolean>} Whether the backend answered the health call.
 */
async function checkConnection(client, statusArea) {
  try {
    await client.getHealth();
  } catch (error) {
    console.error('The backend health check failed.', error);
    showConnectionState(statusArea, false);
    return false;
  }
  showConnectionState(statusArea, true);
  return true;
}

/**
 * Read the engines out of the body of the engines response.
 *
 * The contract is `{"engines": [...]}`. A body of another shape is a failed
 * call, not an empty list.
 *
 * @param {unknown} body - The parsed body of the response.
 * @returns {Engine[]} The engines, in the order of the backend's answer.
 * @throws {Error} When the body holds no list of engines.
 */
function enginesFromResponse(body) {
  const engines = typeof body === 'object' && body !== null ? body.engines : undefined;
  if (!Array.isArray(engines)) {
    throw new Error('The backend sent no list of engines.');
  }
  return engines;
}

/**
 * Say whether an engine can be used now.
 *
 * @param {Engine} engine - An engine of the list.
 * @returns {boolean} Whether the backend reports it as `available`.
 */
function isEngineAvailable(engine) {
  return engine.availability.state === 'available';
}

/**
 * Name an engine the way the page shows it.
 *
 * @param {Engine} engine - An engine of the list.
 * @returns {string} For example `ollama / llama3.2:3b-instruct-q4_0 (local)`.
 */
function describeEngine(engine) {
  return `${engine.provider} / ${engine.model} (${engine.location})`;
}

/**
 * Label an option of the selector.
 *
 * An engine that is not `available` ends with its availability state, for
 * example `ollama-cloud / gpt-oss:120b (cloud) — credential_missing`.
 *
 * @param {Engine} engine - An engine of the list.
 * @returns {string} The label.
 */
function selectorLabel(engine) {
  const name = describeEngine(engine);
  return isEngineAvailable(engine) ? name : `${name} — ${engine.availability.state}`;
}

/**
 * Create an element that holds one piece of text.
 *
 * @param {string} tagName - The kind of the element, for example `span`.
 * @param {string} className - The class of the element, which styles it.
 * @param {string} text - The text of the element.
 * @returns {HTMLElement} The element.
 */
function createTextElement(tagName, className, text) {
  const element = document.createElement(tagName);
  element.className = className;
  element.textContent = text;
  return element;
}

/**
 * Build the selector of the engines: one option per engine, in the order
 * of the list, and the engine in `state.selectedEngineId` chosen.
 *
 * An engine that is not `available` cannot be chosen. When no engine is
 * available, the selector shows one disabled option that says so.
 *
 * @param {Engine[]} engines - The engines, in the order of the backend's answer.
 * @returns {HTMLSelectElement} The selector.
 */
function buildEngineSelector(engines) {
  const selector = document.createElement('select');
  selector.id = ENGINE_SELECTOR_ID;
  selector.className = 'engine-selector';
  selector.setAttribute('aria-labelledby', 'engine-selector-caption');

  if (state.selectedEngineId === null) {
    const option = document.createElement('option');
    option.textContent = NO_ENGINE_TEXT;
    option.disabled = true;
    // A disabled option is painted only when it is selected.
    option.selected = true;
    selector.append(option);
    return selector;
  }

  for (const engine of engines) {
    const option = document.createElement('option');
    option.value = engine.id;
    option.textContent = selectorLabel(engine);
    option.disabled = !isEngineAvailable(engine);
    selector.append(option);
  }
  selector.value = state.selectedEngineId;

  selector.addEventListener('change', () => {
    state.selectedEngineId = selector.value;
  });
  return selector;
}

/**
 * Build the line of one engine for the engine list.
 *
 * @param {Engine} engine - An engine of the list.
 * @returns {HTMLLIElement} The engine's id, provider, model, location and
 *   availability state, followed by the detail of the state when the engine
 *   is not `available`.
 */
function buildEngineItem(engine) {
  const item = document.createElement('li');
  item.className = 'engine-list__item';
  item.dataset.state = engine.availability.state;
  item.append(
    createTextElement('span', 'engine-list__id', engine.id),
    createTextElement('span', 'engine-list__name', describeEngine(engine)),
    createTextElement('span', 'engine-list__state', engine.availability.state),
  );
  if (engine.availability.detail !== null) {
    item.append(
      createTextElement('span', 'engine-list__detail', engine.availability.detail),
    );
  }
  return item;
}

/**
 * Ask the backend for its engines and show them in the engine panel.
 *
 * The engines are shown only when the whole answer could be read; a failed
 * call, or an answer of another shape, shows its message in the panel
 * instead. The first available engine becomes the selected one.
 *
 * @param {ReturnType<typeof createApiClient>} client - The backend API client.
 * @param {EnginePanel} enginePanel - The engine panel.
 */
async function loadEngines(client, enginePanel) {
  try {
    const engines = enginesFromResponse(await client.getEngines());
    const firstAvailable = engines.find(isEngineAvailable) ?? null;
    state.selectedEngineId = firstAvailable === null ? null : firstAvailable.id;

    enginePanel.selectorHost.append(buildEngineSelector(engines));
    enginePanel.list.replaceChildren(...engines.map(buildEngineItem));
  } catch (error) {
    console.error('Loading the engines failed.', error);
    enginePanel.error.textContent = error instanceof Error ? error.message : String(error);
    enginePanel.error.hidden = false;
  }
}

/**
 * Set up the page once its content is loaded.
 *
 * The engines are asked for only when the backend answered the health call.
 * When it did not, the status area alone shows the failure.
 */
async function start() {
  const statusArea = {
    region: requireElement('connection'),
    statusText: requireElement('connection-status'),
    helpText: requireElement('connection-help'),
  };
  const enginePanel = {
    selectorHost: requireElement('engine-selector-host'),
    list: requireElement('engine-list'),
    error: requireElement('engine-error'),
  };
  const client = createApiClient(window.fetch.bind(window));

  const isConnected = await checkConnection(client, statusArea);
  if (isConnected) {
    await loadEngines(client, enginePanel);
  }
}

if (document.readyState === 'loading') {
  document.addEventListener('DOMContentLoaded', start, { once: true });
} else {
  start();
}
