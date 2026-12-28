# Candidate handover decision rules

These pure rules describe fail-closed decisions for stop and enrollment intents, ambiguous process state, failed final verification, rollback before enrollment, and successor-only recovery after enrollment. Synthetic tests exercise races and restart reconciliation. This module performs no service action, persists no intent and cannot verify evidence; a real controller, authenticated fresh checks and independently tested OS behavior remain mandatory.
