# Young Invoker for Rem (Deadlock Mod)

A custom hero mod replacing **Rem** in Valve's **Deadlock** with **Young Invoker** (Dota 2 persona), including custom model rigging, cape/garment tuning, book/tome reading pose & animations, elemental orbs, helper dragon, facial expressions, and persona voice lines.

> **Note:** This is a **lightweight GitHub mirror** containing source scripts, configuration plans, research notes, icons, and test payloads (~148 MB unpacked / ~32 MB compressed). Large local-only working directories (`assets/`, `dist/`, `reports/`, `staging/`, `tools/`, `preview/`) are excluded via `.gitignore`.

## Current Release — Build 99 (2026-11-22)

Two packaging variants are defined in `config/runtime_v99_plan.json`:

| Variant | Default? | Label | Contents |
|---|---|---|---|
| `No_Custom_Soul_Container` | **Yes** | `Invoker - no custom soul container` | 2,289 resources — removes shared soul overrides & unused private Octarine resources so stock souls (or a separate soul mod) are used; keeps all Rem-specific page/feather/elemental effects. |
| `Octarine_All_Heroes` | Optional | `Invoker - Octarine (all heroes)` | 2,305 resources — includes the global Octarine soul override (byte-for-byte identical VPK to Build 98). |

### Installing / Switching Variants
1. Upload both ZIPs as separate files on the mod page.
2. Select **one** full variant in **Manage Files**.
3. Click **Apply** and **fully restart Deadlock**.
4. Disable Build 98 or other older global variants when switching to stock souls.

## Repository Layout

| Path | Description |
|---|---|
| `scripts/` | Python build, rigging, cloth/cape tuning, audit, and packaging scripts |
| `config/` | Runtime plans (`runtime_v*_plan.json`), bindings, garment/orb/dragon/facial configs |
| `research/` | Design notes, root-cause investigations, and per-build verification logs |
| `tests/` | Test payloads and voice topic/full test outputs |
| `Icons/` | Mod icons and UI assets |
| `Launch Cape Editor.cmd` | Local helper launcher for cape editing |
| `Launch Model Preview.cmd` | Local helper launcher for model previewing |
| `RESUME.md` | Working handoff / resume notes |
| `CHANGELOG.md` | Full checkpoint history (formerly `README.md`, Builds 1–99) |

## Repackaging Build 99

The Build 99 variant workflow builds on the read-only Build 98 content/game fields:

```powershell
# 1. Repackage both variants (requires local Build 98 inputs & Deadlock tools)
python scripts/build_soul_variants99.py --include-global

# 2. Parse both payloads and finalize release metadata
python scripts/finalize_soul_variants99.py
```

Audits are written locally to `reports/v99_*_package_audit.json` and `reports/build99/variants.json`.

## Known Limitations

- No in-game test was performed specifically on Build 99; Build 98's existing cloth, book-opening transition, and performance validation caveats carry over.
- Build 98/99 uses a position-only book slide during the opening ramp (clock `40 -> 48`) to keep reading pose capelet clearance; opening transitions can still intersect, and native animated cloth was not simulated.
- Native finger-contact grip appearance still requires manual review.

## History

See [CHANGELOG.md](CHANGELOG.md) for the full checkpoint-by-checkpoint log from Builds 1–99.
