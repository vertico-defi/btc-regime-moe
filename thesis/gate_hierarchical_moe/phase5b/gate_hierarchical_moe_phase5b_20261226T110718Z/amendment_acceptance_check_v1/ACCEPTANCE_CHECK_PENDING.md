# Inspection acceptance guard

An additive fail-closed check verifies the inspector against the frozen code
manifest and requires a separately evidenced operational-deviation acceptance.
Fixture tests show that a missing inspector module is rejected even when
unrelated evidence exists and that missing approval is rejected. Running the
check on this experiment currently rejects acceptance because no operational
deviation has been accepted. The check is restricted to this inspection
requirement and does not by itself establish full Phase 5B acceptance.
