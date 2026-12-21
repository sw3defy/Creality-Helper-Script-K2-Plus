# Final release status - 21 December 2026

Core 0.3.96-dev / Recovery v96 remains installed. The single guarded update
took 35.107 s through the ready menu excluding confirmation waits, above the
30 s maximum. Scoped native protection passed and no transaction remained.

Core 0.3.98-dev / Recovery v96 is the consolidated Git-only candidate.
It removes one duplicate core manifest download and defers site initialization
at menu relaunch, restoring it before operations. The pinned Git manifest is
verified before activation. [Correction and identity](v98-final-performance.md).

The v97 prerelease was withdrawn after source review identified a dispatch
path that could skip site initialization. Its tag remains pinned.

The installed v96 updater would perform the first update to v98. The new
updater's timing has not been measured on the printer. The 30 s limit remains
unaccepted. No additional update is proposed solely to measure it.

External account pairing, live private GitHub backup, normal-print Timelapse
export, native HelixScreen integration and physical uninstall or native restore
remain separately gated. Preserve the existing restrictions. Public installation
stays disabled until the owner approves release.
