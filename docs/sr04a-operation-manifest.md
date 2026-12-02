# SR.04A operation manifest

| Scope | Intended operation |
|---|---|
| Stock Reference Library | Add a protected, firmware identity specific approved bundle and independent recovery environment outside the capture directory. Verify and preserve the original four schema-3 files byte for byte. Stage on the same filesystem and publish without overwriting existing approved data. |
| Recovery support | Preserve the verified recovery executable, bootstrap helpers, UI, integrity checker, reference validator and their manifest outside the removable tree. Keep the existing transaction lock and exact owned path inventory. |
| Complete Uninstall | Remove only registry owned files and exact empty installation directories. Retain the external approved bundle, independent recovery environment, immutable device snapshots, and history. Resume using the external executable and the validated journal. |
| Reinstall | Validate the retained bundle against the current firmware identity and live stock. Stage byte-identical copies for the installed checker and ownership registry. Use the existing library snapshot. |
| Target operations | Stage the independently verified development package in private UDISK storage. Use the production core update, option 32, and production bootstrap after their separate owner confirmations. Verify physical idle before removal. |

Stock files, stock services, hardware actions, and the committed snapshot
and its manifest are outside the write scope.
