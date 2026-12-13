// src/frontend/src/scripts/transactions-api.js

const API_BASE = '/api/v1';
const REQUEST_TIMEOUT_MS = 5000;

/**
 * Cambia a `false` cuando los routers reales de FastAPI estén desplegados.
 * Mientras esté en `true`, usa datos en memoria cumpliendo exactamente el contrato.
 */
const USE_MOCK = true;

// ============================================================================
// DATOS SIMULADOS (MOCK) PARA DESARROLLO EN PARALELO
// ============================================================================

const mockCategories = [
  { id: '11111111-1111-4111-8111-111111111101', name: 'Alimentación', type: 'Need' },
  { id: '11111111-1111-4111-8111-111111111102', name: 'Transporte', type: 'Need' },
  { id: '11111111-1111-4111-8111-111111111103', name: 'Entretenimiento', type: 'Want' },
  { id: '11111111-1111-4111-8111-111111111104', name: 'Ahorro / Deudas', type: 'Saving/Debt' },
];

const mockPayMethods = [
  { id: '22222222-2222-4222-8222-222222222201', name: 'Efectivo', type: 'Cash' },
  { id: '22222222-2222-4222-8222-222222222202', name: 'Nequi', type: 'Digital Wallet' },
  { id: '22222222-2222-4222-8222-222222222203', name: 'Bancolombia', type: 'Bank' },
];

let mockExpenses = [
  {
    id: '33333333-3333-4333-8333-333333333301',
    category_id: '11111111-1111-4111-8111-111111111101',
    paymethod_id: '22222222-2222-4222-8222-222222222202',
    amount_cop: 45000,
    date: new Date().toISOString().slice(0, 10),
    record_state: 'Active',
    created_at: new Date().toISOString(),
    updated_at: new Date().toISOString(),
  },
];

let mockIncomes = [
  {
    id: '44444444-4444-4444-8444-444444444401',
    source: 'Monitoría UNAL',
    amount_cop: 650000,
    expected_date: new Date().toISOString().slice(0, 10),
    actual_date: new Date().toISOString().slice(0, 10),
    record_state: 'Received',
    created_at: new Date().toISOString(),
    updated_at: new Date().toISOString(),
  },
];

// ============================================================================
// HELPER HTTP (Mismo patrón de AbortController y err.status de api-client.js)
// ============================================================================

async function requestJson(path, options = {}) {
  const controller = new AbortController();
  const timeoutId = setTimeout(() => controller.abort(), REQUEST_TIMEOUT_MS);

  const token = localStorage.getItem('access_token');
  const headers = {
    Accept: 'application/json',
    ...(options.body ? { 'Content-Type': 'application/json' } : {}),
    ...(token ? { Authorization: `Bearer ${token}` } : {}),
    ...options.headers,
  };

  try {
    const response = await fetch(`${API_BASE}${path}`, {
      ...options,
      headers,
      signal: controller.signal,
    });

    if (response.status === 401) {
      localStorage.removeItem('access_token');
      window.location.href = '/login';
      const authErr = new Error('Sesión expirada. Inicia sesión nuevamente.');
      authErr.status = 401;
      throw authErr;
    }

    if (response.status === 204) {
      return null;
    }

    const payload = await response.json().catch(() => null);

    if (!response.ok) {
      const detail =
        payload?.detail ||
        `HTTP ${response.status} (${response.statusText || 'Error de servidor'})`;
      const err = new Error(typeof detail === 'string' ? detail : JSON.stringify(detail));
      err.status = response.status;
      throw err;
    }

    return payload;
  } catch (error) {
    if (error.name === 'AbortError') {
      const timeoutErr = new Error('Timeout (5s): El servidor no respondió a tiempo.');
      timeoutErr.status = 504;
      throw timeoutErr;
    }
    throw error;
  } finally {
    clearTimeout(timeoutId);
  }
}

function buildQueryString(params = {}) {
  const query = new URLSearchParams();
  Object.entries(params).forEach(([key, value]) => {
    if (value !== undefined && value !== null && value !== '') {
      query.set(key, String(value));
    }
  });
  const qs = query.toString();
  return qs ? `?${qs}` : '';
}

// ============================================================================
// 1. REFERENCE DATA (Categorías y Medios de Pago activos)
// ============================================================================

export async function getActiveCategories() {
  if (USE_MOCK) return [...mockCategories];
  return requestJson('/categories?only_active=true', { method: 'GET' });
}

export async function getActivePayMethods() {
  if (USE_MOCK) return [...mockPayMethods];
  return requestJson('/paymethods?only_active=true', { method: 'GET' });
}

// ============================================================================
// 2. EXPENSE OPERATIONS (Gastos)
// ============================================================================

export async function listExpenses(filters = {}) {
  if (USE_MOCK) {
    const items = mockExpenses.filter((e) => e.record_state === 'Active');
    return { items, total: items.length, limit: filters.limit ?? 50, offset: filters.offset ?? 0 };
  }
  const qs = buildQueryString(filters);
  return requestJson(`/expenses${qs}`, { method: 'GET' });
}

export async function createExpense(payload) {
  if (USE_MOCK) {
    const amount = Number(payload.amount_cop);
    if (!amount || amount <= 0) {
      const err = new Error('El monto debe ser mayor a 0 COP.');
      err.status = 422;
      throw err;
    }
    const newItem = {
      id: crypto.randomUUID(),
      category_id: payload.category_id,
      paymethod_id: payload.paymethod_id,
      amount_cop: amount,
      date: payload.date,
      record_state: 'Active',
      created_at: new Date().toISOString(),
      updated_at: new Date().toISOString(),
    };
    mockExpenses = [newItem, ...mockExpenses];

    // Simula alerta de sobrecosto (RN-02) si el gasto supera $500.000 COP
    const isOverrun = amount > 500000;
    return {
      ok: true,
      isOverrun,
      alertMessage: isOverrun
        ? 'Has superado el límite asignado para esta categoría.'
        : null,
      item: newItem,
    };
  }

  const data = await requestJson('/expenses', {
    method: 'POST',
    body: JSON.stringify(payload),
  });

  const isOverrun = data.alert === 'Overrun';
  return {
    ok: true,
    isOverrun,
    alertMessage: isOverrun
      ? 'Has superado el límite asignado para esta categoría.'
      : null,
    item: data.expense,
  };
}

export async function updateExpense(expenseId, patch) {
  if (USE_MOCK) {
    const idx = mockExpenses.findIndex((e) => e.id === expenseId);
    if (idx === -1) {
      const err = new Error('Gasto no encontrado.');
      err.status = 404;
      throw err;
    }
    mockExpenses[idx] = {
      ...mockExpenses[idx],
      ...patch,
      updated_at: new Date().toISOString(),
    };
    const isOverrun = Number(mockExpenses[idx].amount_cop) > 500000;
    return {
      ok: true,
      isOverrun,
      alertMessage: isOverrun
        ? 'Has superado el límite asignado para esta categoría.'
        : null,
      item: mockExpenses[idx],
    };
  }

  const data = await requestJson(`/expenses/${expenseId}`, {
    method: 'PATCH',
    body: JSON.stringify(patch),
  });

  const isOverrun = data.alert === 'Overrun';
  return {
    ok: true,
    isOverrun,
    alertMessage: isOverrun
      ? 'Has superado el límite asignado para esta categoría.'
      : null,
    item: data.expense,
  };
}

export async function deleteExpense(expenseId) {
  if (USE_MOCK) {
    mockExpenses = mockExpenses.map((e) =>
      e.id === expenseId ? { ...e, record_state: 'Deleted' } : e
    );
    return { ok: true };
  }

  await requestJson(`/expenses/${expenseId}`, { method: 'DELETE' });
  return { ok: true };
}

// ============================================================================
// 3. INCOME OPERATIONS (Ingresos)
// ============================================================================

export async function listIncomes(filters = {}) {
  if (USE_MOCK) {
    const items = mockIncomes.filter((i) => i.record_state !== 'Deleted');
    return { items, total: items.length, limit: filters.limit ?? 50, offset: filters.offset ?? 0 };
  }
  const qs = buildQueryString(filters);
  return requestJson(`/incomes${qs}`, { method: 'GET' });
}

export async function createIncome(payload) {
  if (USE_MOCK) {
    const amount = Number(payload.amount_cop);
    if (!amount || amount <= 0) {
      const err = new Error('El monto debe ser mayor a 0 COP.');
      err.status = 422;
      throw err;
    }
    const actualDate = payload.actual_date || null;
    const newItem = {
      id: crypto.randomUUID(),
      source: payload.source,
      amount_cop: amount,
      expected_date: payload.expected_date,
      actual_date: actualDate,
      record_state: actualDate ? 'Received' : 'Scheduled',
      created_at: new Date().toISOString(),
      updated_at: new Date().toISOString(),
    };
    mockIncomes = [newItem, ...mockIncomes];
    return { ok: true, isOverrun: false, alertMessage: null, item: newItem };
  }

  const data = await requestJson('/incomes', {
    method: 'POST',
    body: JSON.stringify(payload),
  });

  return {
    ok: true,
    isOverrun: false,
    alertMessage: null,
    item: data.income,
  };
}

export async function updateIncome(incomeId, patch) {
  if (USE_MOCK) {
    const idx = mockIncomes.findIndex((i) => i.id === incomeId);
    if (idx === -1) {
      const err = new Error('Ingreso no encontrado.');
      err.status = 404;
      throw err;
    }
    mockIncomes[idx] = {
      ...mockIncomes[idx],
      ...patch,
      updated_at: new Date().toISOString(),
    };
    return { ok: true, isOverrun: false, alertMessage: null, item: mockIncomes[idx] };
  }

  const data = await requestJson(`/incomes/${incomeId}`, {
    method: 'PATCH',
    body: JSON.stringify(patch),
  });

  return {
    ok: true,
    isOverrun: false,
    alertMessage: null,
    item: data.income,
  };
}

export async function deleteIncome(incomeId) {
  if (USE_MOCK) {
    mockIncomes = mockIncomes.map((i) =>
      i.id === incomeId ? { ...i, record_state: 'Deleted' } : i
    );
    return { ok: true };
  }

  await requestJson(`/incomes/${incomeId}`, { method: 'DELETE' });
  return { ok: true };
}
