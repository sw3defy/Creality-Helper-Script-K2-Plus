# Moonraker transaction challenge

Reviewed the Assignment 003 pin `14f17ef1d10986a0eff828577826e396cdf56993`. A commit marker rename can become visible before the directory fsync succeeds. The previous retry path treated the visible marker as sufficient and could publish the ownership record and registry marker without retrying the failed sync. A disposable fault-injection case now reproduces the rename followed by a sync failure, refuses registration while sync is still failing, and verifies a successful retry without another service restart.

The same ordering applies when retry sees an existing ownership or retirement link and when retry finds the registry already in the desired state. Those paths now establish directory durability before proceeding. This reduces cross-directory durability gaps on retry. The cases simulate system-call failure and do not establish actual printer power-loss behavior.

The deployment plan remains pinned to the submitted Assignment 003 commit pending review. The follow-up durability change needs separate review before choosing a deployment pin. The documented allowlist keeps registry, adopted ownership, camera assets and configuration, and stock files outside promotion. Per-file promotion still requires a reviewed manifest, exclusion of other writers, and a rollback record for each path. A file checked before rename can still be changed by a writer outside the shared lock.

No printer was contacted or modified for this review.
