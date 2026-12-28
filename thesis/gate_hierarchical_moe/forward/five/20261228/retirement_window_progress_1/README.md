# Candidate retirement timing check

This read-only calculation combines an aggregate checkpoint observation with a conservative service-stop budget and checks that the observation is fresh and sufficiently far from the next minute. Synthetic tests cover stale and near-boundary inputs. It does not stop or start a service and does not establish a safe retirement: publisher dependency, pilot, standby, source identity, actual service behavior and reversible rollback remain separate requirements.
