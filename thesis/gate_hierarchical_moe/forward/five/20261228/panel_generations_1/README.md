# Candidate successor panel generations

The active worker and lifecycle candidate can bind a private panel generation to the same worker process. Isolated cold-start and restart tests retain the previous panel, reject stale heartbeats and verify newly produced heartbeats. The complete synthetic lifecycle suite also covers ownership loss and publisher failure recovery.

This is an incomplete implementation milestone. The candidate worker remains restricted to synthetic fixtures. No production service or publisher has been switched, and no blockchain transaction has been performed. The live supervisor, migration decision, controller and full operational acceptance remain outstanding.
