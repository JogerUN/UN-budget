import test from 'node:test';
import assert from 'node:assert/strict';

test('getActiveCategories consulta el endpoint y devuelve las categorías', async () => {
  const originalFetch = globalThis.fetch;
  let requestedUrl;

  globalThis.fetch = async (url) => {
    requestedUrl = String(url);

    return new Response(
      JSON.stringify([
        { id: 'cat-1', name: 'Alimentación', type: 'Need' },
      ]),
      {
        status: 200,
        headers: { 'Content-Type': 'application/json' },
      },
    );
  };

  try {
    const { getActiveCategories } = await import('../src/scripts/transactions-api.js');
    const categories = await getActiveCategories();

    assert.equal(requestedUrl, '/api/v1/categories?only_active=true');
    assert.equal(categories[0].id, 'cat-1');
  } finally {
    globalThis.fetch = originalFetch;
  }
});

test('createExpense envía el DTO y normaliza la alerta Overrun', async () => {
  const originalFetch = globalThis.fetch;
  const originalWindow = globalThis.window;
  let request;

  globalThis.window = {
    localStorage: { getItem: () => 'test-token' },
    location: { href: '' },
  };
  globalThis.fetch = async (url, options) => {
    request = { url: String(url), options };
    return new Response(
      JSON.stringify({
        status: 'Success',
        error: null,
        alert: 'Overrun',
        expense: {
          id: 'expense-1',
          amount_cop: '45000',
          date: '2026-12-12',
          category_id: 'category-1',
          paymethod_id: 'paymethod-1',
          record_state: 'Active',
        },
      }),
      { status: 201, headers: { 'Content-Type': 'application/json' } },
    );
  };

  try {
    const { createExpense } = await import('../src/scripts/transactions-api.js');
    const payload = {
      amount_cop: '45000',
      date: '2026-12-12',
      category_id: 'category-1',
      paymethod_id: 'paymethod-1',
    };
    const result = await createExpense(payload);

    assert.equal(request.url, '/api/v1/expenses');
    assert.equal(request.options.method, 'POST');
    assert.equal(request.options.headers.Authorization, 'Bearer test-token');
    assert.deepEqual(JSON.parse(request.options.body), payload);
    assert.equal(result.ok, true);
    assert.equal(result.isOverrun, true);
    assert.match(result.alertMessage, /superado/i);
    assert.equal(result.item.id, 'expense-1');
  } finally {
    globalThis.fetch = originalFetch;
    if (originalWindow === undefined) delete globalThis.window;
    else globalThis.window = originalWindow;
  }
});

test('createExpense convierte una validación 422 en un error legible', async () => {
  const originalFetch = globalThis.fetch;
  globalThis.fetch = async () => new Response(
    JSON.stringify({
      detail: [{ loc: ['body', 'amount_cop'], msg: 'Input should be greater than 0' }],
    }),
    { status: 422, headers: { 'Content-Type': 'application/json' } },
  );

  try {
    const { createExpense } = await import('../src/scripts/transactions-api.js');
    await assert.rejects(
      createExpense({ amount_cop: 0 }),
      (error) => error.status === 422 && /amount_cop: Input should be greater than 0/.test(error.message),
    );
  } finally {
    globalThis.fetch = originalFetch;
  }
});

test('deleteExpense convierte una respuesta 204 en { ok: true }', async () => {
  const originalFetch = globalThis.fetch;
  let requestedUrl;
  globalThis.fetch = async (url, options) => {
    requestedUrl = { url: String(url), method: options.method };
    return new Response(null, { status: 204 });
  };

  try {
    const { deleteExpense } = await import('../src/scripts/transactions-api.js');
    const result = await deleteExpense('expense-1');

    assert.deepEqual(requestedUrl, { url: '/api/v1/expenses/expense-1', method: 'DELETE' });
    assert.deepEqual(result, { ok: true });
  } finally {
    globalThis.fetch = originalFetch;
  }
});

test('createIncome envía expected_date y actual_date opcional', async () => {
  const originalFetch = globalThis.fetch;
  let request;
  globalThis.fetch = async (url, options) => {
    request = { url: String(url), options };
    return new Response(
      JSON.stringify({
        status: 'Success',
        error: null,
        alert: null,
        income: {
          id: 'income-1',
          source: 'Salario',
          amount_cop: '100000',
          expected_date: '2026-12-20',
          actual_date: null,
          record_state: 'Scheduled',
        },
      }),
      { status: 201, headers: { 'Content-Type': 'application/json' } },
    );
  };

  try {
    const { createIncome } = await import('../src/scripts/transactions-api.js');
    const payload = {
      source: 'Salario',
      amount_cop: '100000',
      expected_date: '2026-12-20',
      actual_date: null,
    };
    const result = await createIncome(payload);

    assert.equal(request.url, '/api/v1/incomes');
    assert.equal(request.options.method, 'POST');
    assert.deepEqual(JSON.parse(request.options.body), payload);
    assert.equal(result.item.record_state, 'Scheduled');
    assert.equal(result.item.expected_date, '2026-12-20');
  } finally {
    globalThis.fetch = originalFetch;
  }
});
