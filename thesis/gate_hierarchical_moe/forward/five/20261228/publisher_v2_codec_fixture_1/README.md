# Synthetic version-two publisher codec fixture

This isolated prototype encodes five named policies into a version-two binary fixture and dispatches version-one input to the unmodified legacy decoder. It retains the existing six-decimal fixed-point numeric convention and explicitly represents unavailable values. Synthetic tests cover both versions and malformed inputs. It does not publish, read wallet secrets, change a live publisher, update on-chain programs or establish consumer compatibility; a real migration requires its own specification, authorization and independent verification.
