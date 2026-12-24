/**
 * Page logic of the Jarvis desktop shell.
 *
 * The page reports whether the backend can be reached: it asks when the page
 * starts and again every five seconds. While the backend answers, the page
 * lists the engines it offers with their availability. The engine a request
 * is sent to is kept in `state.selectedEngineId`. The conversation with that
 * engine is kept in `state.turns`: each message the user sends and each
 * answer that comes back is one turn, every request carries all of the
 * turns, and each answer names the engine that gave it. No credential or
 * other secret is ever read here.
 */

import { createApiClient } from './api.js';

const CONNECTED_TEXT = 'Connected';
const NOT_CONNECTED_TEXT = 'Not connected';
const NO_ENGINE_TEXT = 'No engine available';
const THINKING_TEXT = 'Assistant is thinking…';
const CONNECTION_RECHECK_MS = 5000;
const ENGINE_SELECTOR_ID = 'engine-selector';
const USER_ROLE = 'user';
const ASSISTANT_ROLE = 'assistant';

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
 * The engine that gave an answer, as a chat response names it.
 *
 * @typedef {object} EngineUsed
 * @property {string} id
 * @property {string} provider
 * @property {string} model
 * @property {string} location
 */

/**
 * One turn of the conversation: a message the user sent, or the answer that
 * came back.
 *
 * @typedef {object} Turn
 * @property {'user' | 'assistant'} role
 * @property {string} content
 */

/**
 * The answer of a chat response, once its shape has been checked.
 *
 * @typedef {object} Answer
 * @property {string} content - The text the engine answered.
 * @property {EngineUsed} engine - The engine that answered, as the backend
 *   names it and never something read out of the text.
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
 * The parts of the conversation panel, which the page fills.
 *
 * @typedef {object} ConversationView
 * @property {HTMLElement} panel - The panel, which scrolls to its end.
 * @property {HTMLOListElement} list - One item per turn, the oldest first.
 * @property {HTMLElement} status - The line that says an answer is awaited.
 * @property {HTMLElement} error - The message of a failed request.
 */

/**
 * The parts of the composer, which sends the messages.
 *
 * @typedef {object} Composer
 * @property {HTMLTextAreaElement} input - Where the user writes a message.
 * @property {HTMLButtonElement} sendButton - Sends the message in the input.
 */

/**
 * What the page remembers between events.
 *
 * @typedef {object} PageState
 * @property {boolean} isConnected - Whether the backend answered the last
 *   health call of the page.
 * @property {string | null} selectedEngineId - The engine a request is sent
 *   to. Each list of engines keeps the engine that is selected when the list
 *   still has it as available, and otherwise sets the first available engine,
 *   or `null` when there is none. The selector sets it to the user's choice.
 * @property {boolean} isWaitingForAnswer - Whether a message was sent and its
 *   answer has not come back.
 * @property {Turn[]} turns - The conversation the window shows, the oldest first.
 */

/** @type {PageState} */
const state = {
  isConnected: false,
  selectedEngineId: null,
  isWaitingForAnswer: false,
  turns: [],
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
 * @param {{ provider: string, model: string, location: string }} engine - An
 *   engine of the list, or the engine that gave an answer.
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
 * Pick the engine a request is sent to out of a list of engines.
 *
 * The engine that is selected stays selected when the list still has it and
 * it is still `available`. Otherwise the first available engine is picked, or
 * no engine when the list has none that is available.
 *
 * @param {Engine[]} engines - The engines, in the order of the backend's answer.
 * @returns {string | null} The id of the engine to select.
 */
function selectEngine(engines) {
  const selected = engines.find((engine) => engine.id === state.selectedEngineId);
  if (selected !== undefined && isEngineAvailable(selected)) {
    return state.selectedEngineId;
  }
  const firstAvailable = engines.find(isEngineAvailable) ?? null;
  return firstAvailable === null ? null : firstAvailable.id;
}

/**
 * Ask the backend for its engines and show them in the engine panel.
 *
 * The engines are shown only when the whole answer could be read; a failed
 * call, or an answer of another shape, shows its message in the panel
 * instead. Each call replaces the engines shown before and hides the message
 * of an earlier failed call.
 *
 * @param {ReturnType<typeof createApiClient>} client - The backend API client.
 * @param {EnginePanel} enginePanel - The engine panel.
 */
async function loadEngines(client, enginePanel) {
  try {
    const engines = enginesFromResponse(await client.getEngines());
    state.selectedEngineId = selectEngine(engines);

    enginePanel.selectorHost.replaceChildren(buildEngineSelector(engines));
    enginePanel.list.replaceChildren(...engines.map(buildEngineItem));
    enginePanel.error.hidden = true;
  } catch (error) {
    console.error('Loading the engines failed.', error);
    enginePanel.error.textContent = error instanceof Error ? error.message : String(error);
    enginePanel.error.hidden = false;
  }
}

/**
 * Bring the page in line with the answer of a health check.
 *
 * The engines are loaded whenever the backend answers and did not answer
 * before: when the page starts, and when a connection that was lost is back.
 * The conversation is left as it is in every case, and the Send button
 * follows the connection.
 *
 * @param {boolean} isConnected - Whether the backend answered the health call.
 * @param {ReturnType<typeof createApiClient>} client - The backend API client.
 * @param {EnginePanel} enginePanel - The engine panel.
 * @param {Composer} composer - The composer.
 */
async function applyConnectionAnswer(isConnected, client, enginePanel, composer) {
  const isNewlyConnected = isConnected && !state.isConnected;
  state.isConnected = isConnected;
  if (isNewlyConnected) {
    await loadEngines(client, enginePanel);
  }
  refreshComposer(composer);
}

/**
 * Keep asking whether the backend is serving, every five seconds.
 *
 * A check starts only once the one before it has ended, so one check is
 * pending at most, also when a check is slow. The status area alone reports
 * the answer: a backend that stopped turns the page to "Not connected" and
 * disables Send, and one that answers again loads the engines and lets Send
 * be used. The engines are not asked for while the backend is down.
 *
 * @param {ReturnType<typeof createApiClient>} client - The backend API client.
 * @param {Parameters<typeof showConnectionState>[0]} statusArea - The status area.
 * @param {EnginePanel} enginePanel - The engine panel.
 * @param {Composer} composer - The composer.
 */
function watchConnection(client, statusArea, enginePanel, composer) {
  const recheck = async () => {
    const isConnected = await checkConnection(client, statusArea);
    await applyConnectionAnswer(isConnected, client, enginePanel, composer);
    setTimeout(recheck, CONNECTION_RECHECK_MS);
  };
  setTimeout(recheck, CONNECTION_RECHECK_MS);
}

/**
 * Say whether the page can send a message now: the backend must have answered
 * its last health check, an engine must be selected, and no answer may be
 * awaited.
 *
 * @returns {boolean} Whether a message can be sent.
 */
function canSend() {
  return state.isConnected && state.selectedEngineId !== null && !state.isWaitingForAnswer;
}

/**
 * Bring the input and the Send button in line with the state of the page.
 *
 * The input is disabled only while an answer is awaited. The Send button is
 * disabled whenever no message can be sent.
 *
 * @param {Composer} composer - The composer.
 */
function refreshComposer(composer) {
  composer.input.disabled = state.isWaitingForAnswer;
  composer.sendButton.disabled = !canSend();
}

/**
 * Enter or leave the state in which an answer is awaited. The line that says
 * so, the input and the Send button follow.
 *
 * @param {Composer} composer - The composer.
 * @param {ConversationView} conversation - The conversation panel.
 * @param {boolean} isWaiting - Whether an answer is awaited.
 */
function setWaiting(composer, conversation, isWaiting) {
  state.isWaitingForAnswer = isWaiting;
  refreshComposer(composer);
  conversation.status.textContent = THINKING_TEXT;
  conversation.status.hidden = !isWaiting;
}

/**
 * Scroll the conversation to its end, where the newest turn is.
 *
 * @param {ConversationView} conversation - The conversation panel.
 */
function scrollToLatestTurn(conversation) {
  conversation.panel.scrollTop = conversation.panel.scrollHeight;
}

/**
 * Build the item of one turn for the conversation.
 *
 * The item shows who is speaking and the text of the turn. The item of an
 * answer ends with the line that names the engine that gave it.
 *
 * @param {Turn} turn - The turn to show.
 * @param {EngineUsed | null} engine - The engine that gave the answer, or
 *   `null` for a message of the user.
 * @returns {HTMLLIElement} The item.
 */
function buildTurnItem(turn, engine) {
  const item = document.createElement('li');
  item.className = `turn turn--${turn.role}`;
  item.dataset.role = turn.role;
  item.append(
    createTextElement('span', 'turn__role', turn.role === USER_ROLE ? 'You' : 'Assistant'),
    createTextElement('p', 'turn__content', turn.content),
  );
  if (engine !== null) {
    item.append(createTextElement('p', 'turn__engine', `Answered by ${describeEngine(engine)}`));
  }
  return item;
}

/**
 * Read the answer and the engine that gave it out of the body of a chat
 * response.
 *
 * The contract is `{"message": {"role": "assistant", "content": "..."},
 * "engine": {...}}`. A body of another shape, an answer without text and an
 * answer that names no engine are failed responses, not answers.
 *
 * @param {unknown} body - The parsed body of the response.
 * @returns {Answer} The answer and the engine that gave it.
 * @throws {Error} When the body holds no answer that names its engine.
 */
function answerFromResponse(body) {
  const isBody = typeof body === 'object' && body !== null;
  const message = isBody ? body.message : null;
  const engine = isBody ? body.engine : null;
  const hasAnswer =
    typeof message === 'object' &&
    message !== null &&
    message.role === ASSISTANT_ROLE &&
    typeof message.content === 'string' &&
    message.content.trim() !== '';
  const hasEngine =
    typeof engine === 'object' &&
    engine !== null &&
    typeof engine.provider === 'string' &&
    typeof engine.model === 'string' &&
    typeof engine.location === 'string';
  if (!hasAnswer || !hasEngine) {
    throw new Error('The backend sent no answer that names its engine.');
  }
  return { content: message.content, engine };
}

/**
 * Send the message in the input to the selected engine and show its answer.
 *
 * The message becomes a turn of the conversation and stays there when the
 * request fails. Every request carries the whole conversation, so a later
 * message carries the earlier turns. A failed request shows its message in
 * the conversation, and no answer is invented for it. A message of nothing
 * but spaces is not sent.
 *
 * @param {ReturnType<typeof createApiClient>} client - The backend API client.
 * @param {ConversationView} conversation - The conversation panel.
 * @param {Composer} composer - The composer.
 */
async function sendMessage(client, conversation, composer) {
  const engineId = state.selectedEngineId;
  const text = composer.input.value.trim();
  if (text === '' || !canSend()) {
    return;
  }

  composer.input.value = '';
  const question = { role: USER_ROLE, content: text };
  state.turns.push(question);
  conversation.list.append(buildTurnItem(question, null));
  conversation.error.hidden = true;
  setWaiting(composer, conversation, true);
  scrollToLatestTurn(conversation);

  try {
    // The request carries the conversation as it is when the message leaves.
    const response = await client.sendChat(engineId, [...state.turns]);
    const answer = answerFromResponse(response);
    const turn = { role: ASSISTANT_ROLE, content: answer.content };
    state.turns.push(turn);
    conversation.list.append(buildTurnItem(turn, answer.engine));
  } catch (error) {
    console.error('The chat request failed.', error);
    conversation.error.textContent = error instanceof Error ? error.message : String(error);
    conversation.error.hidden = false;
  } finally {
    setWaiting(composer, conversation, false);
    scrollToLatestTurn(conversation);
  }
}

/**
 * Send the message in the input from the keyboard: Enter sends it, and
 * Shift+Enter adds a new line to the input. An Enter that confirms the text of
 * an input method is left to the input.
 *
 * @param {KeyboardEvent} event - The key event of the input.
 * @param {ReturnType<typeof createApiClient>} client - The backend API client.
 * @param {ConversationView} conversation - The conversation panel.
 * @param {Composer} composer - The composer.
 */
function sendOnEnter(event, client, conversation, composer) {
  if (event.key !== 'Enter' || event.shiftKey || event.isComposing) {
    return;
  }
  event.preventDefault();
  sendMessage(client, conversation, composer);
}

/**
 * Set up the page once its content is loaded.
 *
 * The engines are asked for only when the backend answered the health call.
 * When it did not, the status area alone shows the failure and no message
 * can be sent. The page keeps asking, so it shows a backend that starts again
 * and loads the engines then.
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
  const conversation = {
    panel: requireElement('conversation'),
    list: requireElement('turn-list'),
    status: requireElement('conversation-status'),
    error: requireElement('conversation-error'),
  };
  const composer = {
    input: requireElement('message-input'),
    sendButton: requireElement('send-button'),
  };
  const client = createApiClient(window.fetch.bind(window));

  composer.sendButton.addEventListener('click', () => {
    sendMessage(client, conversation, composer);
  });
  composer.input.addEventListener('keydown', (event) => {
    sendOnEnter(event, client, conversation, composer);
  });
  // The selector of the engines sets `state.selectedEngineId`. A change of it
  // reaches the host it sits in, so the Send button is brought in line here.
  enginePanel.selectorHost.addEventListener('change', () => refreshComposer(composer));

  const isConnected = await checkConnection(client, statusArea);
  await applyConnectionAnswer(isConnected, client, enginePanel, composer);
  watchConnection(client, statusArea, enginePanel, composer);
}

if (document.readyState === 'loading') {
  document.addEventListener('DOMContentLoaded', start, { once: true });
} else {
  start();
}
