# Read-only legacy checkpoint check

This incomplete transition component reads a consistent legacy checkpoint and reports only aggregate roster, exposure, pending-action, halted and freshness checks. Its synthetic tests check the flat and non-flat cases. A flat snapshot can race a new action and does not authorize retirement; pilot completion, publisher compatibility, standby, resource checks and a tested reversible control path remain separately required.
