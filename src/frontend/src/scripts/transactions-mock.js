// Será reemplazado por el cliente API real implementado por Kevin.
// src/frontend/src/scripts/transactions-mock.js
// Mock temporal en memoria exclusivamente para pruebas de UI (UB-08).
// No contiene llamadas HTTP ni conexión al backend (tarea de transactions-api.js).

const mockCategories = [
  { id: 'cat-1', name: 'Alimentación', type: 'Need', is_active: true },
  { id: 'cat-2', name: 'Transporte', type: 'Need', is_active: true },
  { id: 'cat-3', name: 'Servicios y Hogar', type: 'Need', is_active: true },
  { id: 'cat-4', name: 'Entretenimiento', type: 'Want', is_active: true },
  { id: 'cat-5', name: 'Ahorro Programado', type: 'Saving/Debt', is_active: true },
  { id: 'cat-legacy', name: 'Suscripciones Antiguas', type: 'Want', is_active: false },
];

const mockPayMethods = [
  { id: 'pm-1', name: 'Efectivo', type: 'Cash', is_active: true },
  { id: 'pm-2', name: 'Tarjeta Débito', type: 'Bank', is_active: true },
  { id: 'pm-3', name: 'Transferencia / Nequi', type: 'Digital Wallet', is_active: true },
  { id: 'pm-legacy', name: 'Cuenta Cerrada', type: 'Bank', is_active: false },
];

let mockExpenses = [
  {
    id: 'exp-101',
    category_id: 'cat-1',
    paymethod_id: 'pm-3',
    amount_cop: 45000,
    date: '2026-12-12',
    record_state: 'Active',
  },
  {
    id: 'exp-102',
    category_id: 'cat-legacy',
    paymethod_id: 'pm-legacy',
    amount_cop: 29900,
    date: '2026-12-05',
    record_state: 'Active',
  },
];

let mockIncomes = [
  {
    id: 'inc-201',
    source: 'Quincena',
    amount_cop: 1200000,
    expected_date: '2026-12-10',
    actual_date: '2026-12-10',
    record_state: 'Received',
  },
];

function createHttpError(message, status) {
  const err = new Error(message);
  err.status = status;
  return err;
}

export async function getCategories({ only_active = true } = {}) {
  return only_active
    ? mockCategories.filter((c) => c.is_active !== false)
    : [...mockCategories];
}

export async function getPayMethods({ only_active = true } = {}) {
  return only_active
    ? mockPayMethods.filter((p) => p.is_active !== false)
    : [...mockPayMethods];
}

export async function getActiveCategories() {
  return getCategories({ only_active: true });
}

export async function getActivePayMethods() {
  return getPayMethods({ only_active: true });
}

export async function listExpenses() {
  const items = mockExpenses.filter((e) => e.record_state !== 'Deleted');
  return { items, total: items.length, limit: 50, offset: 0 };
}

export async function createExpense(payload) {
  const amount_cop = Number(payload?.amount_cop);
  if (!Number.isFinite(amount_cop) || amount_cop <= 0) {
    throw createHttpError('amount_cop: Input should be greater than 0', 422);
  }

  const created = {
    id: `exp-${Date.now()}`,
    category_id: payload.category_id,
    paymethod_id: payload.paymethod_id,
    amount_cop,
    date: payload.date,
    record_state: 'Active',
  };
  mockExpenses.unshift(created);

  const isOverrun = amount_cop > 300000;
  return {
    ok: true,
    isOverrun,
    alertMessage: isOverrun
      ? 'Advertencia simulada: Este gasto supera el límite presupuestado para la categoría.'
      : null,
    item: created,
  };
}

export async function deleteExpense(id) {
  const target = mockExpenses.find((e) => e.id === id && e.record_state !== 'Deleted');
  if (!target) {
    throw createHttpError('Transaction not found or already deleted.', 404);
  }
  target.record_state = 'Deleted';
  return { ok: true };
}

export async function listIncomes() {
  const items = mockIncomes.filter((i) => i.record_state !== 'Deleted');
  return { items, total: items.length, limit: 50, offset: 0 };
}

export async function createIncome(payload) {
  const amount_cop = Number(payload?.amount_cop);
  if (!Number.isFinite(amount_cop) || amount_cop <= 0) {
    throw createHttpError('amount_cop: Input should be greater than 0', 422);
  }

  const actual_date = payload.actual_date || null;
  const created = {
    id: `inc-${Date.now()}`,
    source: payload.source,
    amount_cop,
    expected_date: payload.expected_date,
    actual_date,
    record_state: actual_date ? 'Received' : 'Scheduled',
  };
  mockIncomes.unshift(created);

  return { ok: true, isOverrun: false, alertMessage: null, item: created };
}

export async function deleteIncome(id) {
  const target = mockIncomes.find((i) => i.id === id && i.record_state !== 'Deleted');
  if (!target) {
    throw createHttpError('Transaction not found or already deleted.', 404);
  }
  target.record_state = 'Deleted';
  return { ok: true };
}
