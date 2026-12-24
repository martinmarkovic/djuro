/**
 * HTTP client for the Jarvis backend API.
 *
 * Builds the requests for the health, engines and chat endpoints and maps
 * every failure to an Error that carries a stable `code` and a message for the
 * user. The fetch implementation is passed in, so the client depends on neither
 * the window nor the network. It holds no credentials and no application state.
 */

const DEFAULT_BASE_URL = 'http://127.0.0.1:8000';
const API_PREFIX = '/api/v1';

/**
 * Describe a failed call to the backend.
 *
 * @param {string} message - Text shown to the user.
 * @param {string} code - Stable name of the kind of failure.
 * @param {unknown} [cause] - The underlying error, when there is one.
 * @returns {Error & { code: string }} The error to throw.
 */
function backendError(message, code, cause) {
  const error = cause === undefined ? new Error(message) : new Error(message, { cause });
  error.code = code;
  return error;
}

/**
 * Read the error that the backend reported in the body of a failed response.
 *
 * The contract is `{"error": {"code": "...", "message": "..."}}`. A body that
 * is not JSON, or that is not of this shape, is reported as a bad response.
 *
 * @param {Response} response - A response whose `ok` is false.
 * @returns {Promise<Error & { code: string }>} The error to throw.
 */
async function errorFromResponse(response) {
  let body;
  try {
    body = await response.json();
  } catch (error) {
    return backendError('Invalid response from backend', 'backend_bad_response', error);
  }
  const detail = typeof body === 'object' && body !== null ? body.error : null;
  const hasDetail =
    typeof detail === 'object' &&
    detail !== null &&
    typeof detail.code === 'string' &&
    typeof detail.message === 'string' &&
    detail.message !== '';
  if (!hasDetail) {
    return backendError('Invalid response from backend', 'backend_bad_response');
  }
  return backendError(detail.message, detail.code);
}

/**
 * Call the backend and return the parsed JSON body of a successful response.
 *
 * @param {typeof fetch} fetchLike - The fetch implementation to use.
 * @param {string} url - The full URL of the endpoint.
 * @param {RequestInit} init - The method, headers and body of the request.
 * @returns {Promise<any>} The JSON body of the response.
 * @throws {Error & { code: string }} `backend_unreachable` when the call itself
 *   fails; the backend's own `code` and message, or `backend_bad_response`,
 *   when the response is not ok.
 */
async function request(fetchLike, url, init) {
  let response;
  try {
    response = await fetchLike(url, init);
  } catch (error) {
    throw backendError('Cannot reach the Jarvis backend.', 'backend_unreachable', error);
  }
  if (!response.ok) {
    throw await errorFromResponse(response);
  }
  return response.json();
}

/**
 * Create a client for the Jarvis backend API.
 *
 * @param {typeof fetch} fetchLike - The fetch implementation; in the page,
 *   `window.fetch` bound to the window.
 * @param {string} [baseUrl] - Base URL of the backend, without a trailing slash.
 * @returns {{ getHealth: () => Promise<any>, getEngines: () => Promise<any>,
 *   sendChat: (engineId: string, messages: Array<{ role: string, content: string }>) => Promise<any> }}
 */
export function createApiClient(fetchLike, baseUrl = DEFAULT_BASE_URL) {
  if (typeof fetchLike !== 'function') {
    throw new TypeError('createApiClient needs a fetch function.');
  }
  if (typeof baseUrl !== 'string' || baseUrl.trim() === '') {
    throw new TypeError('createApiClient needs the backend base URL.');
  }
  const root = baseUrl.trim().replace(/\/+$/, '');

  return {
    /** Report that the backend process is serving. */
    getHealth() {
      return request(fetchLike, `${root}${API_PREFIX}/health`, { method: 'GET', headers: {} });
    },

    /** List the configured engines with their availability. */
    getEngines() {
      return request(fetchLike, `${root}${API_PREFIX}/engines`, {
        method: 'GET',
        headers: {},
      });
    },

    /**
     * Send a whole conversation to one engine and return its answer.
     *
     * @param {string} engineId - Id of the engine that must answer.
     * @param {Array<{ role: string, content: string }>} messages - The whole conversation.
     */
    sendChat(engineId, messages) {
      return request(fetchLike, `${root}${API_PREFIX}/chat`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ engine_id: engineId, messages }),
      });
    },
  };
}
