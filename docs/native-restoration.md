# Native restoration

## Stock Moonraker

Visible Option 02 classifies the installed service first. A healthy stock
installation is left alone. For supported differences, the proposed file list
comes from the device-specific approved reference and matching read-only ROM.
The operation permits only verified Python source files under the native
Moonraker tree. It refuses incompatible builds, unsafe metadata, changed service
definitions, links, special files and unsupported differences. Unknown files
are preserved for review. It does not replace Moonraker with upstream software.

After explicit confirmation and live idle checks, the transaction stops and
starts only Moonraker, verifies Moonraker and Klipper readiness, and retains
original bytes and metadata in a root-only independent recovery record. An
interrupted transaction must be recovered before another operation. The menu
offers rollback; the retained `recovery.py --rollback` in the transaction
directory provides the independent route. Do not remove the journal manually.
Actual printer compatibility and service recovery remain subject to physical
acceptance.

## Selective Configuration Restore

Visible Option 15 selects a local backup and shows a private comparison. For
`printer.cfg`, the supported operation projects only `[respond] default_type`
from the backup onto the current file, and only when it matches the verified
native ROM value. Other content is preserved. Custom response prefixes,
ambiguous formatting, unsupported native settings and motion, calibration,
CFS or safety settings require separate review. Other paths require an exact
approved build and byte-pair policy.

The confirmed transaction preserves the previous bytes and metadata and
retains independent recovery support. Native reload is separately authorized.
The restore never replaces the complete configuration directory. Keep private
backups and recovery records on the printer. No native restoration or reload
was performed in this offline assignment.
