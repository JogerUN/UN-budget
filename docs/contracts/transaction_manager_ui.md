# UN-Budget — Transaction Manager UI & Frontend Client Contract

**Owner:** Frontend UI — Transaction Manager (`TransactionForm.astro`, `TransactionList.astro`, `transactions.astro`)  
**Consumer / Provider:** Frontend API Client (`src/frontend/src/scripts/transactions-api.js`)  
**Related documents:**
- `docs/contracts/api_endpoints.md` (§3, §4, §5, §6, §9)
- `docs/01_Architectural_and_Detailed_Design.md`
- `docs/02_Interaction_and_Data_Design.md`
- `docs/decisions/naming_convention.md`

**Base Client Module:** `src/frontend/src/scripts/transactions-api.js` (consumes `/api/v1/...` via Nginx reverse proxy)  
**Conventions:** `PascalCase.astro` (components) · `kebab-case.astro` (pages) · `kebab-case.js` (scripts) · `camelCase` (JS functions/variables) · `snake_case` (API JSON fields) · `UUID` strings · `COP` monetary values.

---

## 1. Purpose

This document defines the public interface between the **Transaction Manager UI** (Astro components and page controller) and the **Frontend API Client** (`transactions-api.js`).

Its purpose is to decouple visual rendering and DOM handling from HTTP communication, allowing UI development and API integration to proceed in parallel while staying strictly aligned with `docs/contracts/api_endpoints.md`.
