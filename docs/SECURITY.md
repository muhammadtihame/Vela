# Security & Privacy

## Threat Model & Controls

1. **Prompt Injection from Untrusted Screen Content**:
   - All OCR text, UI trees, and screen summaries are screened by `backend/app/services/prompt_guard.py`.
   - Embedded delimiter escapes (`</untrusted_screen_content>`) are neutralized.
   - Untrusted text is fenced inside `<untrusted_screen_content>...</untrusted_screen_content>` and flagged in audit logs.
2. **Mandatory Confirmation Gate (Server-Side)**:
   - Even if an AI model sets `requires_confirmation: false`, `tool_router.py` enforces explicit user approval for:
     - Sending messages/emails/posts
     - Submitting applications
     - Payments, purchases, transfers
     - Deleting files/data
     - Sharing private/personal profile fields
     - Changing security/password/2FA settings
3. **Sensitive Screen Content Protection**:
   - Android Accessibility Service pauses screen uploads whenever a password field is focused and replaces password text with `[REDACTED_PASSWORD]`.
   - Backend skips frames marked sensitive or containing SSN/card patterns and redacts them before storage or reasoning.
   - Memory API rejects secrets, API keys, SSNs, and card numbers.
4. **Data Protection & Transport**:
   - Passwords hashed with `bcrypt` (cost 12).
   - Memory entries encrypted at rest with Fernet (AES-128-CBC + HMAC-SHA256).
   - Realtime connections use short-lived JWT tokens (default 5 min TTL).
   - Screen frames are never permanently stored by default (`STORE_SCREEN_FRAMES=false`).
   - Cleartext HTTP disabled in Android release config (`network_security_config.xml`).
5. **Auditability**:
   - Registration, login, session start/end, prompt-injection detections, confirmation requests, approvals, rejections, and verification outcomes are written to `audit_events`.
