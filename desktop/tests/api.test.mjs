import { test } from 'node:test';
import assert from 'node:assert/strict';
import { createApiClient } from '../src/api.js';

// Helper to create a mock fetch-like function that records the last call
function mockFetch(response) {
  const fn = async (input, init) => {
    fn.lastCall = { input, init };
    return response;
  };
  fn.lastCall = null;
  return fn;
}

// Helper to create a mock Response object
function mockResponse({ ok = true, status = 200, jsonData = null, jsonError = null } = {}) {
  return {
    ok,
    status,
    json: async () => {
      if (jsonError) throw jsonError;
      return jsonData;
    },
  };
}

// ---- Happy path tests ----
test('getHealth resolves with JSON body and calls fetch correctly', async () => {
  const data = { status: 'ok' };
  const response = mockResponse({ ok: true, jsonData: data });
  const fetchLike = mockFetch(response);

  const client = createApiClient(fetchLike);
  const result = await client.getHealth();

  assert.deepStrictEqual(result, data);
  const { input, init } = fetchLike.lastCall;
  assert.strictEqual(input, 'http://127.0.0.1:8000/api/v1/health');
  assert.strictEqual(init?.method, 'GET');
  assert.deepStrictEqual(init?.headers, {});
});

test('getEngines resolves with JSON body and calls fetch correctly', async () => {
  const data = [{ id: 'engine1' }];
  const response = mockResponse({ ok: true, jsonData: data });
  const fetchLike = mockFetch(response);

  const client = createApiClient(fetchLike);
  const result = await client.getEngines();

  assert.deepStrictEqual(result, data);
  const { input, init } = fetchLike.lastCall;
  assert.strictEqual(input, 'http://127.0.0.1:8000/api/v1/engines');
  assert.strictEqual(init?.method, 'GET');
});

test('sendChat resolves with JSON body and calls fetch with proper POST request', async () => {
  const engineId = 'engine1';
  const messages = [{ role: 'user', content: 'Hi' }];
  const data = { reply: 'Hello' };
  const response = mockResponse({ ok: true, jsonData: data });
  const fetchLike = mockFetch(response);

  const client = createApiClient(fetchLike);
  const result = await client.sendChat(engineId, messages);

  assert.deepStrictEqual(result, data);
  const { input, init } = fetchLike.lastCall;
  assert.strictEqual(input, 'http://127.0.0.1:8000/api/v1/chat');
  assert.strictEqual(init?.method, 'POST');
  const expectedBody = JSON.stringify({ engine_id: engineId, messages });
  assert.strictEqual(init?.body, expectedBody);
  const headers = {};
  for (const [k, v] of Object.entries(init?.headers ?? {})) {
    headers[k.toLowerCase()] = v;
  }
  assert.strictEqual(headers['content-type'], 'application/json');
});

// ---- Error handling tests ----
async function expectReject(promise, expectedMessage, expectedCode) {
  try {
    await promise;
    assert.fail('Expected promise to reject');
  } catch (err) {
    assert.strictEqual(err.message, expectedMessage);
    assert.strictEqual(err.code, expectedCode);
  }
}

test('getHealth rejects with backend error code and message when response not ok and JSON error body', async () => {
  const errorBody = { error: { code: 'health_unavailable', message: 'Health check failed' } };
  const response = mockResponse({ ok: false, jsonData: errorBody });
  const fetchLike = mockFetch(response);
  const client = createApiClient(fetchLike);
  await expectReject(
    client.getHealth(),
    'Health check failed',
    'health_unavailable'
  );
});

test('getEngines rejects with backend_unreachable when fetch rejects', async () => {
  const fetchLike = async () => {
    throw new Error('Network error');
  };
  const client = createApiClient(fetchLike);
  await expectReject(
    client.getEngines(),
    'Cannot reach the Jarvis backend.',
    'backend_unreachable'
  );
});

test('sendChat rejects with backend_bad_response when non‑JSON error body', async () => {
  const response = mockResponse({ ok: false, jsonError: new Error('Invalid JSON') });
  const fetchLike = mockFetch(response);
  const client = createApiClient(fetchLike);
  await expectReject(
    client.sendChat('engine1', []),
    'Invalid response from backend',
    'backend_bad_response'
  );
});
