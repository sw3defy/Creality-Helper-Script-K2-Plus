# v74 controlled acceptance — stopped at integrity guard

The owner authorized the exact [v74 candidate](v74-frontend-discovery-candidate.md).
The archive and component digest matched after staging. The normal updater
stopped before confirmation and publication because its incoming integrity
checker rejected the registered standalone Timelapse service owner. No core
update or frontend update took place. Core 0.3.70-dev / recovery v73 remains
installed, all four add-ons remain active, native readiness passed and no
transaction journal was present at the final read-only check.

The retained diagnostic reported “Unrecognized Helper Script service owner.”
The registry contained the active Timelapse 2.1.0 service and its three exact
registered resources. The checker recognized only Fluidd, Mainsail and Camera.
The v75 source correction adds only the Timelapse-specific paths, targets,
version and state to the existing ownership checks. Unknown paths, versions
and resource metadata still fail closed.

Preparation took 14.561 s including 0.782 s transfer. The updater reached the
live stock check, which took 15.906 s, then failed. No successful
preparation-to-ready-menu duration or standalone startup was measured.
Overlapping preflight phase timings are not additive. The full private trace
was retained. The mandatory 30 s core target remains unverified for v75.

Frontend bridge updates, dashboard verification and Option 17 backup were not
run. The supported v74 frontend update requires the pinned distribution
archives and a scoped full feature-tree transaction; there is no bridge-only
update in that release. Both retained official archives matched their pinned
hashes. No trusted Git executable was found at the supported paths. No
dependency was installed.

No hardware command, native service restart, reboot, stock modification or
retry was performed. A new exact package requires separate owner approval.
