# Failure Modes

> Have in mind that this is only to understand how each scenario is structure and their differences between them. Therefore, just take it as a document that helps to be more familiar.

Each failure scenario is documented with the next structure in mind:

* Trigger (what causes it)
* HTTP status
* Error code (from your exception system)
* Response shape (example)
* Audit log entry (what gets logged)

## Scenarios

### 400 Bad Request

* **Trigger**: Invalid request body, missing required fields
* **Status**: 400
* **Error code**: `BAD_REQUEST`
* **Response**: `{"error": {"code": "BAD_REQUEST", "message": "...", "details": {...}, "path": "..."}}`
* **Audit log**: Validation failure, client IP, endpoint

### 401 Unauthorized

* **Trigger**: Missing, invalid, or expired session cookie
* **Status**: 401
* **Error code**: `UNAUTHORIZED`
* **Response**: `{"error": {"code": "UNAUTHORIZED", "message": "Not authenticated", "details": {"reason": "The user is not authenticated"}, "path": "..."}}`
* **Audit log**: Auth failure, client IP, endpoint, reason (missing/invalid/expired)

### 403 Forbidden

* **Trigger**: Authenticated user attempts to access/modify another user's resource
* **Status**: 403
* **Error code**: `FORBIDDEN`
* **Response**: `{"error": {"code": "FORBIDDEN", "message": "Permission denied", "details": {"reason": "Permission to access denied"}, "path": "..."}}`
* **Audit log**: Authz denial, user ID, target resource ID, client IP, endpoint

### 404 Not Found

* **Trigger**: Requested resource does not exist or is not accessible (soft-deleted)
* **Status**: 404
* **Error code**: `NOT_FOUND`
* **Response**: `{"error": {"code": "NOT_FOUND", "message": "Resource not found", "details": {"reason": "The resource requested was not found"}, "path": "..."}}`
* **Audit log**: Not found, user ID, target resource ID, client IP, endpoint

### 409 Conflict

* **Trigger**: Resource conflict (e.g., duplicate email on registration, concurrent modification)
* **Status**: 409
* **Error code**: `CONFLICT`
* **Response**: `{"error": {"code": "CONFLICT", "message": "Resource conflict", "details": {"reason": "A conflict with the resource occurred"}, "path": "..."}}`
* **Audit log**: Conflict, user ID, conflicting field/value, client IP, endpoint

### 422 Unprocessable Entity

* **Trigger**: Pydantic validation error (invalid types, constraints, enum values)
* **Status**: 422
* **Error code**: `VALIDATION_ERROR`
* **Response**: `{"error": {"code": "VALIDATION_ERROR", "message": "Invalid request payload or parameters", "details": [...], "path": "..."}}`
* **Audit log**: Validation error, client IP, endpoint, field errors

### 500 Internal Server Error

* **Trigger**: Unexpected exception (DB connection failure, bug, external service down)
* **Status**: 500
* **Error code**: `INTERNAL_SERVER_ERROR`
* **Response**: `{"error": {"code": "INTERNAL_SERVER_ERROR", "message": "An unexpected internal server error occurred.", "path": "..."}}`
* **Audit log**: Exception traceback, user ID (if authenticated), client IP, endpoint, method
