// HTTP client for the transaction endpoints defined in docs/contracts/api_endpoints.md.

const API_BASE = '/api/v1';
const REQUEST_TIMEOUT_MS = 5000;
const AUTH_TOKEN_KEY = 'access_token';

function createApiError(message, status) {
  const error = new Error(message);
  error.status = status;
  return error;
}

function formatValidationErrors(detail) {
  if (!Array.isArray(detail)) return null;

  const messages = detail.map((issue) => {
    const location = Array.isArray(issue?.loc)
      ? issue.loc.filter((part) => !['body', 'query', 'path'].includes(part)).join('.')
      : '';
    const message = issue?.msg || 'Dato inválido';
    return location ? `${location}: ${message}` : message;
  });

  return messages.length ? messages.join('; ') : null;
}

function getErrorMessage(payload, response) {
  const detail = payload?.detail;
  if (typeof detail === 'string') return detail;

  const validationMessage = formatValidationErrors(detail);
  if (validationMessage) return validationMessage;

  if (typeof payload?.error === 'string') return payload.error;

  return `HTTP ${response.status} (${response.statusText || 'Error de servidor'})`;
}

function getAccessToken() {
  if (typeof window === 'undefined') return null;

  try {
    return window.localStorage.getItem(AUTH_TOKEN_KEY);
  } catch {
    return null;
  }
}

function clearAccessToken() {
  try {
    window.localStorage.removeItem(AUTH_TOKEN_KEY);
  } catch {
    // Storage may be disabled; the 401 is still propagated to the caller.
  }
}

async function requestJson(path, options = {}) {
  const controller = new AbortController();
  const timeoutId = setTimeout(() => controller.abort(), REQUEST_TIMEOUT_MS);
  const token = getAccessToken();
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
      clearAccessToken();
      if (typeof window !== 'undefined') window.location.href = '/login';
    }

    if (response.status === 204) {
      if (!response.ok) {
        throw createApiError(getErrorMessage(null, response), response.status);
      }
      return null;
    }

    const payload = await response.json().catch(() => null);
    if (!response.ok) {
      throw createApiError(getErrorMessage(payload, response), response.status);
    }

    return payload;
  } catch (error) {
    if (error?.name === 'AbortError') {
      throw createApiError('La solicitud tardó demasiado. Intenta de nuevo.', 504);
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

  const search = query.toString();
  return search ? `?${search}` : '';
}

function normalizeRegistration(data, resourceKey, responseStatus) {
  if (data?.status && data.status !== 'Success') {
    throw createApiError(data.error || 'No se pudo completar la operación.', responseStatus);
  }

  const isOverrun = data?.alert === 'Overrun';
  return {
    ok: true,
    isOverrun,
    alertMessage: isOverrun
      ? 'Has superado el monto presupuestado para esta categoría.'
      : null,
    item: data?.[resourceKey],
  };
}

// Reference data
export async function getCategories({ only_active = true } = {}) {
  const query = buildQueryString({ only_active });
  return requestJson(`/categories${query}`, { method: 'GET' });
}

export async function getPayMethods({ only_active = true } = {}) {
  const query = buildQueryString({ only_active });
  return requestJson(`/paymethods${query}`, { method: 'GET' });
}

export async function getActiveCategories() {
  return getCategories({ only_active: true });
}

export async function getActivePayMethods() {
  return getPayMethods({ only_active: true });
}

// Expenses
export async function listExpenses(filters = {}) {
  const query = buildQueryString(filters);
  return requestJson(`/expenses${query}`, { method: 'GET' });
}

export async function createExpense(payload) {
  const data = await requestJson('/expenses', {
    method: 'POST',
    body: JSON.stringify(payload),
  });
  return normalizeRegistration(data, 'expense', 201);
}

export async function updateExpense(expenseId, patch) {
  const data = await requestJson(`/expenses/${encodeURIComponent(expenseId)}`, {
    method: 'PATCH',
    body: JSON.stringify(patch),
  });
  return normalizeRegistration(data, 'expense', 200);
}

export async function deleteExpense(expenseId) {
  await requestJson(`/expenses/${encodeURIComponent(expenseId)}`, { method: 'DELETE' });
  return { ok: true };
}

// Incomes
export async function listIncomes(filters = {}) {
  const query = buildQueryString(filters);
  return requestJson(`/incomes${query}`, { method: 'GET' });
}

export async function createIncome(payload) {
  const data = await requestJson('/incomes', {
    method: 'POST',
    body: JSON.stringify(payload),
  });
  return normalizeRegistration(data, 'income', 201);
}

export async function updateIncome(incomeId, patch) {
  const data = await requestJson(`/incomes/${encodeURIComponent(incomeId)}`, {
    method: 'PATCH',
    body: JSON.stringify(patch),
  });
  return normalizeRegistration(data, 'income', 200);
}

export async function deleteIncome(incomeId) {
  await requestJson(`/incomes/${encodeURIComponent(incomeId)}`, { method: 'DELETE' });
  return { ok: true };
}
