# Candidate active-account processor

This journal-backed processor restores the causal clock and HMM, handles the fixed five-account cohort, commits decisions and events, and supports a sticky no-new-entry drain. Its isolated test restarts with five synthetic open positions and confirms the resumed drain matches an uninterrupted reference through flat closure. It has no feed, resource monitor, launcher, publisher migration, retirement controller or authorization to begin trading. Full production integration and live verification remain outstanding.
