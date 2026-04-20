# Stage 4 Tests and Docs Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Finish Stage 4 by tightening exception-path coverage and adding the core project documentation set for usage, architecture, API reference, and hardware integration.

**Architecture:** Keep behavior changes small and focused on surfacing clearer API errors and stable task-state semantics. Deliver documentation as separate top-level Markdown files so future hardware integration and frontend work can reference stable, human-readable entry points.

**Tech Stack:** FastAPI, pytest, existing mock devices and services, Markdown docs

---

## File Map

- Create: `ARCHITECTURE.md`
- Create: `API_REFERENCE.md`
- Create: `HARDWARE_INTEGRATION.md`
- Create: `tests/integration/test_api_error_scenarios.py`
- Modify: `raman_autofocus/api/routes.py`
- Modify: `raman_autofocus/services/device_manager.py`
- Modify: `raman_autofocus/services/autofocus_service.py`
- Modify: `README.md`

### Task 1: Add Error-Path API Tests

**Files:**
- Create: `tests/integration/test_api_error_scenarios.py`
- Modify: `tests/integration/test_api_autofocus.py`

- [ ] **Step 1: Write failing tests for stage out-of-bounds, Raman disconnected, and duplicate autofocus start**
- [ ] **Step 2: Run the targeted tests and verify they fail for the expected reasons**
- [ ] **Step 3: Implement the minimal API/service changes needed to return stable error responses**
- [ ] **Step 4: Re-run the targeted tests and confirm they pass**
- [ ] **Step 5: Commit**

### Task 2: Polish Task State and API Semantics

**Files:**
- Modify: `raman_autofocus/services/autofocus_service.py`
- Modify: `raman_autofocus/api/routes.py`
- Test: `tests/integration/test_api_error_scenarios.py`

- [ ] **Step 1: Write failing tests for no-result-yet semantics and history exposure after task completion**
- [ ] **Step 2: Run those tests and verify the failures are behavior mismatches**
- [ ] **Step 3: Adjust task-state handling and API responses without expanding scope**
- [ ] **Step 4: Re-run the targeted tests and confirm they pass**
- [ ] **Step 5: Commit**

### Task 3: Deliver Documentation Set

**Files:**
- Create: `ARCHITECTURE.md`
- Create: `API_REFERENCE.md`
- Create: `HARDWARE_INTEGRATION.md`
- Modify: `README.md`

- [ ] **Step 1: Update README with project overview, installation, startup, mock mode, and test commands**
- [ ] **Step 2: Add architecture documentation describing layers, responsibilities, and extension points**
- [ ] **Step 3: Add API reference for REST routes, WebSocket events, and SDK examples**
- [ ] **Step 4: Add hardware integration guidance mapping vendor docs into adapter templates**
- [ ] **Step 5: Review docs for consistency with the current codebase**
- [ ] **Step 6: Commit**

### Task 4: Final Verification

**Files:**
- Test: `tests/integration/test_api_error_scenarios.py`
- Test: `tests/integration/test_api_autofocus.py`
- Test: `tests/integration/test_autofocus_engine.py`
- Test: `tests/unit/*.py`

- [ ] **Step 1: Run the full test suite**
- [ ] **Step 2: Run the mock autofocus example**
- [ ] **Step 3: Inspect git status and confirm only intended docs and code changes remain**
- [ ] **Step 4: Commit the Stage 4 finish line if needed**

## Self-Review

- Spec coverage: this plan covers the requested Stage 4 areas of tests, mock/integration robustness, and the required documentation set.
- Placeholder scan: tasks point to exact files and concrete outcomes.
- Type consistency: the plan keeps the existing Stage 3 service and API interfaces as the integration surface.
