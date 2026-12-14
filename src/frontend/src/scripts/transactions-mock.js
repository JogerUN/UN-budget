// src/frontend/src/scripts/transactions-mock.js
// Mock temporal en memoria exclusivamente para pruebas de UI (UB-08).
// Será reemplazado por el cliente API real implementado por Kevin.

const mockCategories = [
  { id: 'cat-1', name: 'Alimentación' },
  { id: 'cat-2', name: 'Transporte' },
  { id: 'cat-3', name: 'Servicios y Hogar' },
  { id: 'cat-4', name: 'Entretenimiento' },
];

const mockPayMethods = [
  { id: 'pm-1', name: 'Efectivo' },
  { id: 'pm-2', name: 'Tarjeta Débito' },
  { id: 'pm-3', name: 'Transferencia / Nequi' },
];

let mockExpenses = [
  {
    id: 'exp-101',
    amount: 45000,
    expense_date: '2026-12-12',
    category_id: 'cat-1',
    pay_method_id: 'pm-3',
  },
];

let mockIncomes = [
  {
    id: 'inc-201',
    amount: 1200000,
    source: 'Quincena',
    actual_date: '2026-12-10',
  },
];

export async function getActiveCategories() {
  return [...mockCategories];
}

export async function getActivePayMethods() {
  return [...mockPayMethods];
}

export async function getExpenses() {
  return [...mockExpenses];
}

export async function getIncomes() {
  return [...mockIncomes];
}

export async function createExpense(payload) {
  const created = { id: `exp-${Date.now()}`, ...payload };
  mockExpenses.unshift(created);

  // Simula alerta no bloqueante de sobregiro si el gasto supera 300.000 COP
  const overrunWarning =
    Number(payload.amount) > 300000
      ? 'Advertencia simulada: Este gasto supera el límite presupuestado para la categoría.'
      : null;

  return { ok: true, data: created, overrunWarning };
}

export async function createIncome(payload) {
  const created = { id: `inc-${Date.now()}`, ...payload };
  mockIncomes.unshift(created);
  return { ok: true, data: created };
}

export async function deleteExpense(id) {
  mockExpenses = mockExpenses.filter((item) => item.id !== id);
  return { ok: true };
}

export async function deleteIncome(id) {
  mockIncomes = mockIncomes.filter((item) => item.id !== id);
  return { ok: true };
}
