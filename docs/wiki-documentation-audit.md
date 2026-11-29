# K2 Plus documentation audit and staging report

The source audit compared the maintenance candidate `db6d6b84a9982c5da4a4e89dadeb34e683087827` with the public Helper Script default branch at `3e457f22922467cd6a5d712952d852c3541206ec`. The public repository had no release records or advertised tags, its default branch contained only the suspension README and launcher stub, and public installation remains suspended. The published Pages site was accessible but included older menu numbers and development results. Existing printer installations can contain different historical code.

## Staged deliverables

- [Pages source and complete change list](https://github.com/sw3defy/Creality-Helper-Script-Wiki-K2-Plus/compare/main...documentation/maintenance-wiki-audit), latest commit `a859d51245367a936a0a12a8503cf65cb058d5e9`. The staging branch falls outside the main-only Pages deployment workflow.
- [Native GitHub Wiki import](https://github.com/sw3defy/Creality-Helper-Script-Wiki-K2-Plus/tree/a859d51245367a936a0a12a8503cf65cb058d5e9/wiki-import), all 50 pages plus sidebar, generated from that same Pages tree. The shared maintenance reference matches byte for byte across the helper repository, the Pages file and the Wiki export. SHA-256 `249ced2f7b839be72371b761b37ed5daea59917f073673a15daacf49519eb767`.
- Helper repository changes on the maintenance branch cover `README.md`, `CHANGELOG.md`, `docs/wiki-maintenance-reference.md`, `docs/export-pages-wiki.mjs` and this audit report. The existing deployment proposal and pin are unchanged.

## Page review

The Pages source audit inventoried 49 existing pages across the landing page and changelog, Helper Script, firmware, configuration, improvements, hardware and slicer sections. Thirty-six received corrections and one candidate reference was added. The import includes the remaining 13 retained pages. Images, branding, theme overrides, CSS and the deployment workflow are unchanged. The Tools page now points to the existing vendor recovery pages instead of duplicating their historical procedures.

The complete Pages file list is in the branch comparison above. The file groups are:

- Landing and history. `docs/index.md` and `docs/changelog.md`.
- Configuration. `access-to-web-interface.md`, `configure-camera.md`, and `index.md`.
- Firmware. `index.md`, `install-and-update-rooted-firmware-k2plus.md`, `reset-factory-settings.md`, and `restore-previous-firmware-k2plus.md`.
- Helper Script navigation and operations. `index.md`, `helper-script-installation.md`, `install-menu/index.md`, `backup-menu/index.md`, `tools-menu/index.md`, `backup-and-restore-klipper-configuration-files.md`, `restore-a-previous-firmware-k2plus.md`, `safe-update-audit.md`, and the new `maintenance-candidate.md`.
- Feature references. Moonraker, Fluidd, Mainsail, CFS, Entware, fan and useful macros, Z-offset, M600, KAMP, shapers, Timelapse, HelixScreen, Git Backup, Mobileraker, OctoEverywhere and SimplyPrint. Existing feature descriptions and illustrations were retained with maintenance gates.
- Other references. `docs/others/index.md` and `docs/others/useful-links.md`.
- Repository metadata. `README.md`, `mkdocs.yml` and the generated `wiki-import/` tree.

The candidate reference covers options 0–29 and removal numbering, blocked and unavailable actions, the withdrawn whole-tree bootstrap, the pinned existing-install Mainsail update, native and separate update-manager policy, exact camera preservation, firmware and storage gates, service and dependency checks, backups and rollback, and read-only diagnostics. Historical pages retain older operating context with release and safety labels.

## Validation and publication

| Check | Result |
| --- | --- |
| MkDocs strict build | Passed using MkDocs 1.6.1, Material 9.8.2 and GLightbox 0.5.3. |
| Browser coverage | All 50 staged pages rendered in headless Edge at 1440×900 and 390×844. All 100 navigation checks returned HTTP 200 with a page heading and no measured document-width overflow. |
| Pages local references | 3,721 rendered internal link and resource references checked. No broken files or HTML fragments after fixes. |
| Wiki import references | 152 Wiki-relative Markdown page references resolved over 50 pages and navigation. Hosted GitHub Wiki rendering remains unverified. |
| Public external links | At the latest staging commit, 59 of 62 unique HTTP destinations returned 200. GitHub signup and two existing Ko-fi destinations returned 403 to the automated client. They were retained as unverified. Two former Creality 404s were replaced with reachable official URLs. |
| Published Pages | All 49 existing published routes returned 200. The stage fixes stale content in those pages. Public output remains on the existing deployment. |
| Native GitHub Wiki | GitHub reports the repository Wiki feature enabled. The Wiki URL redirects to the repository home and its separate Wiki Git endpoint returned repository not found. There was no accessible live page tree to audit, amend or render. The import is staged for a later Wiki initialization or access grant. |

Platform URLs: [GitHub Wiki](https://github.com/sw3defy/Creality-Helper-Script-K2-Plus/wiki) and [GitHub Pages](https://sw3defy.github.io/Creality-Helper-Script-Wiki-K2-Plus/).

Publication remains gated. No platform production branch was modified, no Wiki content was published, and no printer was accessed. Fluidd Option 2, Safe Update Manager Option 29, hardware-gated features and the deployment pin retain their existing status.

Independent review withheld candidate acceptance over a Mainsail rollback failure path. The synchronized draft records the fail-closed routes, test-only transaction and exact-byte results for the newly proposed offline archive. The deployment pin remains unchanged. [Technical review](https://github.com/sw3defy/Creality-Helper-Script-K2-Plus/pull/7#issuecomment-7249190236)
