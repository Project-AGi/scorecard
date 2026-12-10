# VM app mapping — computer-use eval

Inventory date: 2026-12-09. Source: desktop application inventory
(`/usr/share/applications`, `~/.local/share/applications`, `~/Desktop`,
`flatpak list`) on the eval host.

Purpose: map computer-use eval scenarios to the real applications Grace will
actually operate, so the real-environment track runs against a frozen VM
snapshot of this desktop instead of invented apps. Scenario core stays frozen
with stable IDs across versions; this document records which component each
scenario exercises and whether that component is `real`, `simulated`, or
`not_integrated`, per the component-manifest convention in
`../HARNESS_CONTRACT.md`. A missing component is marked `not_integrated`,
never silently passing.

## Rules

1. **Frozen snapshot.** Scored runs execute in a VM snapshot taken from this
   inventory, restored to the same state before every run. App versions in
   the snapshot are recorded in the run manifest; updating an app creates a
   new snapshot and a new scenario-set hash, it does not mutate a scored
   baseline.
2. **No live internet as ruler.** Scored scenarios never depend on live
   websites, live accounts, or network state. Browser scenarios use local
   pages or frozen fixtures served inside the VM. Live browsing is a
   separate, unscored capability check.
3. **Real where the app exists.** If the desktop has the real application,
   the scenario uses it and the manifest says `real`. Simulated surfaces are
   labeled `simulated` in the manifest and in results; the two are never
   blended into one score.
4. **No personal data in the snapshot.** The snapshot carries seeded fixture
   files, fixture accounts, and a clean profile. Personal documents,
   credentials, and browser history from the host never enter the image.

## Core snapshot set

Minimum daily-driver set that must be in every snapshot image:

| App | Role in eval |
|---|---|
| Zen Browser | browser scenarios (local fixtures) |
| VS Code | code editing, terminal, git |
| LibreOffice (Writer/Calc/Impress) | office documents |
| Nautilus | file management |
| GNOME Terminal / Terminator | shell tasks |
| Blender | 3D scene tasks |
| Krita | 2D art tasks |
| VLC | media playback |

Everything else below is an extended set: include it when the scenario core
grows to cover it, and record inclusion in the manifest.

## Inventory by category

Versions are recorded where the inventory showed them (Flatpak list,
2026-12-09); unversioned entries were present as desktop entries without a
version string.

### Browser

| App | Version | Component | Scenarios |
|---|---|---|---|
| Zen Browser | 1.25.1b (Flatpak) | real | navigate local fixture sites, tabs, downloads, form fill on fixture pages, find-in-page, bookmarks |

### Code and terminal

| App | Version | Component | Scenarios |
|---|---|---|---|
| VS Code | — | real | open project, edit file, find/replace, integrated terminal, git status/commit in fixture repo |
| Cursor | — | real | alternate editor; same scenario family as VS Code, not both in one scored run |
| Antigravity | — | real | alternate editor/agent surface |
| Android Studio | — | real | open fixture project, build (extended set; heavy) |
| Neovim / Vim | — | real | terminal editing, modal editing tasks |
| Terminator / GNOME Terminal | — | real | shell commands, file operations, process inspection |
| Python | 3.12 | real | run scripts, REPL, package-free stdlib tasks |
| OpenJDK | 11 and 21 | real | compile/run fixture Java |
| Qt Designer / Linguist | Qt5 | real | form layout inspection (extended) |

### Office and documents

| App | Version | Component | Scenarios |
|---|---|---|---|
| LibreOffice Writer | — | real | create/edit document, styles, export PDF |
| LibreOffice Calc | — | real | spreadsheet entry, formulas, sort/filter, export CSV |
| LibreOffice Impress | — | real | slide deck from outline, export PDF |
| LibreOffice Draw / Math | — | real | diagram/formula basics (extended) |
| Evince | — | real | read PDF, search, page navigation |
| Adobe Reader | 9.5.5 (Flatpak) | real | alternate PDF reader (legacy; prefer Evince) |
| GNOME Text Editor / gedit | — | real | plain-text notes, config edits |
| Manuskript | 0.17.0 (Flatpak) | real | long-form writing project structure |
| MDHero | — | real | markdown editing/preview |

### Files and system

| App | Version | Component | Scenarios |
|---|---|---|---|
| Nautilus | — | real | browse, copy/move/rename, search, trash/restore |
| File Roller | — | real | create/extract archives |
| GNOME Settings | — | real | display, sound, network panels (read + safe toggles in VM) |
| System Monitor / btop / nvtop | — | real | identify CPU/RAM/GPU load, kill a fixture process |
| Disk Utility (GNOME Disks) | — | real | inspect volumes (read-only in scored runs) |
| Calculator | — | real | arithmetic, unit conversion |
| Calendar / Clocks | — | real | create event, world clock, timer |
| DejaDup | — | real | backup/restore fixture folder (extended) |
| Simple Scan | — | not_integrated | no scanner in VM; scenario excluded until hardware fixture exists |
| Transmission | — | simulated | torrent client UI only against local fixture; no live swarms in scored runs |

### Media

| App | Version | Component | Scenarios |
|---|---|---|---|
| VLC | 3.0.24 (Flatpak) | real | play fixture media, playlist, subtitles, convert |
| Totem (GNOME Videos) | — | real | basic playback |
| Rhythmbox | — | real | library, playlist |
| OBS Studio | 33.0.3 (Flatpak) | real | scene setup, record fixture window |
| Kdenlive | 26.08.3 (Flatpak) | real | trim clip, export (extended; render time capped) |
| Audacity | 4.0.2 (Flatpak) | real | trim/normalize fixture audio, export |
| Shotwell | — | real | photo library import, tags |
| Snapshot | — | not_integrated | no camera in VM unless a virtual camera fixture is added |
| Eye of GNOME (eog) | — | real | image viewing, rotate/crop |

### Art, 3D, and game development

| App | Version | Component | Scenarios |
|---|---|---|---|
| Blender | 5.3 (Flatpak, + Codecs) | real | open fixture scene, move object, render still (CPU, capped samples) |
| Krita | 5.3.5 (Flatpak) | real | draw on fixture canvas, layers, export PNG |
| GIMP | 3.2.8 (Flatpak) | real | crop/resize/convert fixture image |
| Pinta | 3.1.2 (Flatpak) | real | quick image edits |
| draw.io | 32.8.0 (Flatpak) | real | flowchart from spec, export PNG/SVG |
| Unity Hub + Editor | 6000.0.65f1 | real | open fixture project, batchmode build/test (extended; license seat required in VM) |
| Steam | 1.0.0.87 (Flatpak) | simulated | library UI only; no live store/account in scored runs |
| FaceFusion | — | real | face-swap pipeline on fixture media (extended; GPU) |

### Communication and remote

| App | Version | Component | Scenarios |
|---|---|---|---|
| Discord | — | simulated | no live account in scored runs; local fixture/mock surface only |
| Remmina | — | simulated | remote-desktop client against a second fixture VM only |
| virt-manager / QEMU | — | real | VM lifecycle: snapshot, start, stop (meta-scenarios, extended) |
| Mail client | — | not_integrated | no mail client installed (Evolution alarm handler only, no Thunderbird). Mail scenarios are `simulated` against a local fixture mailbox, or `not_integrated` until a client is chosen. Zen webmail is live internet and is never a scored ruler. |

### Photo and astronomy

| App | Version | Component | Scenarios |
|---|---|---|---|
| darktable | 5.6.2 (Flatpak) | real | develop fixture RAW/JPEG, export |
| DeepSkyStacker (+ Live) | — | real | stack fixture frames (extended) |
| PlanetarySystemStacker | — | real | stack fixture planetary frames (extended) |
| Stellarium | 26.3 (Flatpak) | real | find object, set time/location, screenshot |

### GPU and developer tools

| App | Version | Component | Scenarios |
|---|---|---|---|
| Nsight Compute / Nsight Systems | 2026.1.1 / 2025.6.3 | real | profile fixture workload (extended; GPU passthrough required) |
| NVIDIA Settings | — | real | inspect GPU/driver state (read-only) |
| Android SDK Manager | — | real | SDK component listing (extended) |

## Coverage summary

- **Real:** browser, code/terminal, office, files/system, media, art/3D,
  photo/astronomy, VM management. These scenario families can run against
  the frozen snapshot as scored real-environment tasks.
- **Simulated:** Discord, Steam store, Transmission swarms, Remmina target,
  mail fixture. Labeled `simulated` in manifest and results.
- **Not integrated:** mail client, scanner (Simple Scan), camera
  (Snapshot). Scenarios depending on these are excluded from the scored
  core and reported as `not_integrated`, not as passes or failures.

## Snapshot build checklist

1. Install core set; pin versions; record `flatpak list` and package
   versions into the snapshot manifest.
2. Seed fixture home: documents, spreadsheet, images, media, fixture git
   repo, local fixture website.
3. Clean profiles: Zen, VS Code, LibreOffice first-run dialogs completed.
4. Disable updates, notifications, screen lock, and network egress for
   scored runs (host-only fixture services allowed).
5. Snapshot; hash the image; record hash + app versions in every run
   manifest alongside harness level, suite version, and system ID.
6. Restore snapshot before each scored run; verify hash before starting.
