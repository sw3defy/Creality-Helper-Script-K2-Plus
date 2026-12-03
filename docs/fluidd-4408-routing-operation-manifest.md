# Full Fluidd 4408 routing operation manifest

Status: design manifest only. No target access, mount, file operation, service
change, or physical acceptance occurred while preparing this document.

## Accepted constraints

- Full Fluidd is presented at `http://<printer>:4408` through the already
  existing native nginx listener.
- Full Mainsail remains on 4409. Native Moonraker remains on 7125.
- Native Fluidd has no alternate port. Disabling/removing Full Fluidd must
  reveal the native Fluidd tree at the same native nginx route.
- Native nginx configuration, its service, Creality files, network settings,
  Moonraker, camera routes, and startup resources are not edited.
- Historical direct Fluidd ports 8088/8090 and native Fluidd 8090 are
  superseded. They are not fallback choices.

## Candidate operation manifest (not yet implemented or approved for target)

| Resource | Operation | Ownership and verification requirement |
|---|---|---|
| Official Fluidd v1.38.1 distribution | Stage a pinned archive into an independently owned public-readable asset tree. | Verify the accepted archive SHA-256, every extracted path, file hash, exact public permissions, and a complete manifest. Do not write to `/usr/share/fluidd` directly. |
| Moonraker auth bridge | Add an independently owned bridge asset and a derived Fluidd entry document that references it. | Preserve the upstream archive unchanged. Record the derived entry-document hash separately from the official release manifest; never log secrets. Verify exact-once forwarding and native auth behavior with synthetic responses. |
| Native document root `/usr/share/fluidd` | Bind the owned Full Fluidd tree over this path while enabled. | Never unlink, rename, chmod, chown, or write native files. Verify mount source, target, type, and identity against the feature registry before treating it as active. |
| Native-tree verification view | Bind the original native directory to a private, independently owned verification target before covering the native path. | Must be root-only, exact and read-only after staging. Integrity checks must compare that preserved view against the approved stock reference, mapped to the original native paths. A missing, changed, or ambiguous mount fails closed. |
| Fluidd procd definition and boot links | Add only exact allowlisted Helper Script-owned resources. | Hash/mode/owner/target must match the registry. They start the owned route supervisor; native nginx is not restarted. |
| Ownership registry extension | Add an exact mount/presentation record to the Fluidd feature only. | Schema migration must be atomic, backward-compatible for existing non-mounted records, reject unknown keys, and bind source/target/native-view paths to constants rather than user input. |
| Transaction/recovery journals | Record prepare, native-view-mounted, Full-Fluidd-mounted, verified, unmounted, and rolled-back phases. | Recovery can only unmount an exact registered mount whose live source and target match. It must preserve unknown mounts and all unowned files. Independent recovery must reveal native Fluidd without relying on the Fluidd server, Moonraker, or nginx restart. |
| Disable/remove | Stop the owned supervisor, unmount Full Fluidd, verify the original document root is visible, then unmount the verification view. | Removal deletes only registry-verified add-on paths and owned service resources. Native files and the approved baseline remain byte-identical. |

## Blocking implementation work

The current registry and integrity checker support exact files and procd
resources, but do not represent mount identity or compare a covered native
directory through a preserved read-only verification view. The current
feature server also assumes it owns an independent HTTP listener, and the
recovery bundle has no mount-aware fail-closed unmount path. Those are code
gaps; the routing design is not implemented by this manifest.

Before a mount implementation can be considered safe, implement and test:

1. A strict Linux mountinfo parser with exact source/target matching.
2. Atomic registry/journal schema changes and recovery for every partial mount
   phase.
3. Integrity-checker path remapping from the preserved native view to the
   approved `/usr/share/fluidd` reference entries.
4. Public static-tree permissions that let the actual native nginx worker read
   the files without widening access to private Helper Script data.
5. Transactional install, update, disable, remove, core update, and independent
   Complete Uninstall behavior.
6. Synthetic tests for pre-existing/foreign mounts, interrupted operations,
   duplicate supervisor instances, missing source, wrong source, permission
   failures, and exact restoration of the stock view.

No Full Fluidd route should be activated until those offline gates pass and a
separate physical acceptance is authorized. Physical motion testing remains
suspended because of the unresolved motion incident.
