# Read-only standby edit-scope safeguard

Before a workspace edit, the guard compares intended paths with the active standby's declared source bindings, preflight evidence and state directories. It authenticates the existing supervisor process and fails on known conflicts. It does not modify or signal services.

The result covers known declarations only and is not permission to change unlisted paths. Dynamic dependencies can remain unidentified. Production authorization, publisher resolution, controller integration, warm-up and handover remain outstanding.
