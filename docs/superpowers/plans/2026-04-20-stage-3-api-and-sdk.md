# Stage 3 API and SDK Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build the Stage 3 integration layer: REST API, WebSocket status push, task control, and Python SDK access around the existing autofocus core.

**Architecture:** Keep the autofocus engine in `core/` and expose it through thin service and API layers. Introduce one session-oriented service to manage task lifecycle and history, plus one WebSocket hub to broadcast state changes without coupling the engine directly to FastAPI handlers.

**Tech Stack:** FastAPI, asyncio, Pydantic, httpx, pytest, existing mock devices and autofocus engine

---

## File Map

- Create: `raman_autofocus/api/websocket_manager.py` for WebSocket connection tracking and broadcast
- Create: `raman_autofocus/schemas/api.py` for REST request/response payloads
- Create: `tests/integration/test_api_autofocus.py` for REST and WebSocket behavior
- Modify: `raman_autofocus/services/device_manager.py` to expose connect/disconnect/move/acquire helpers
- Modify: `raman_autofocus/services/autofocus_service.py` to manage run status, history, stop requests, and progress events
- Modify: `raman_autofocus/api/routes.py` to add Stage 3 endpoints
- Modify: `raman_autofocus/app.py` to wire the WebSocket hub and autofocus service into application state
- Modify: `raman_autofocus/sdk/client.py` to expose device and autofocus API helpers
- Modify: `README.md` to reflect Stage 3 runtime and endpoint usage

### Task 1: Define API Contracts

**Files:**
- Create: `raman_autofocus/schemas/api.py`
- Test: `tests/integration/test_api_autofocus.py`

- [ ] **Step 1: Write the failing API contract tests**
- [ ] **Step 2: Run the API tests to verify missing schema imports fail**
- [ ] **Step 3: Add request and response schemas for stage move, Raman acquire, autofocus start/status/result/history, and config**
- [ ] **Step 4: Run the API tests again to verify the next failure moves to missing routes**
- [ ] **Step 5: Commit**

### Task 2: Add Device Control Service Methods

**Files:**
- Modify: `raman_autofocus/services/device_manager.py`
- Test: `tests/integration/test_api_autofocus.py`

- [ ] **Step 1: Write the failing device endpoint tests for connect/disconnect, stage position/move, and Raman acquire**
- [ ] **Step 2: Run those tests to verify route or method failures**
- [ ] **Step 3: Add service methods for connect/disconnect, current stage position, bounded stage moves, and Raman acquisition at current Z**
- [ ] **Step 4: Re-run the targeted tests and confirm they pass**
- [ ] **Step 5: Commit**

### Task 3: Add Autofocus Task Lifecycle and Event Broadcast

**Files:**
- Create: `raman_autofocus/api/websocket_manager.py`
- Modify: `raman_autofocus/services/autofocus_service.py`
- Test: `tests/integration/test_api_autofocus.py`

- [ ] **Step 1: Write the failing autofocus API tests for start, stop, status, result, history, and WebSocket progress**
- [ ] **Step 2: Run those tests to verify failures are caused by missing lifecycle support**
- [ ] **Step 3: Extend `AutofocusService` with background task execution, in-memory status model, latest result/history storage, and cooperative stop**
- [ ] **Step 4: Add a WebSocket manager that can accept clients and broadcast lifecycle/progress events**
- [ ] **Step 5: Re-run the targeted tests and confirm lifecycle behavior is green**
- [ ] **Step 6: Commit**

### Task 4: Expose Stage 3 REST and WebSocket Endpoints

**Files:**
- Modify: `raman_autofocus/api/routes.py`
- Modify: `raman_autofocus/app.py`
- Test: `tests/integration/test_api_autofocus.py`

- [ ] **Step 1: Write the failing route coverage tests for all Stage 3 endpoints**
- [ ] **Step 2: Run the targeted tests and verify failures point to missing handlers**
- [ ] **Step 3: Implement REST routes for device lifecycle, stage move/position, Raman acquire, autofocus control/status/result/history, and config**
- [ ] **Step 4: Implement `/ws/status` for real-time events**
- [ ] **Step 5: Wire `device_manager`, `autofocus_service`, and `websocket_manager` into FastAPI app state**
- [ ] **Step 6: Re-run Stage 3 integration tests and confirm they pass**
- [ ] **Step 7: Commit**

### Task 5: Expand the Python SDK and Docs

**Files:**
- Modify: `raman_autofocus/sdk/client.py`
- Modify: `README.md`
- Test: `tests/integration/test_api_autofocus.py`

- [ ] **Step 1: Write the failing SDK usage tests around health, device status, autofocus start, status polling, and result fetch**
- [ ] **Step 2: Run the targeted tests to verify SDK methods are missing**
- [ ] **Step 3: Add SDK methods for Stage 3 endpoints**
- [ ] **Step 4: Update `README.md` with startup and API usage for Stage 3**
- [ ] **Step 5: Run the full test suite and confirm everything passes**
- [ ] **Step 6: Commit**

## Self-Review

- Spec coverage: this plan covers the requested Stage 3 outputs for REST API, WebSocket state push, and Python SDK access to autofocus workflows.
- Placeholder scan: steps are concrete and map to exact files; no deferred “TODO later” tasks are left in the plan.
- Type consistency: the plan keeps `AutofocusRunConfig`, `AutofocusResult`, `DeviceManager`, and `AutofocusService` as the existing core integration points.
