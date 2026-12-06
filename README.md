<div align="center">

# Colossus Addon Mod — Universal Commercial CAP Fix

**Readable source of the Colossus Addon Mod (CAM) Universal Commercial CAP Fix for SimCity 4**

[![License: LGPL v2.1](https://img.shields.io/badge/License-LGPL_v2.1-blue.svg)](LICENSE)
[![Game: SimCity 4](https://img.shields.io/badge/Game-SimCity%204-orange.svg)](#requirements)
[![Version: 1.1.641](https://img.shields.io/badge/SC4-1.1.641%20(digital)-green.svg)](#requirements)
[![Release](https://img.shields.io/github/v/release/CAMTeam/Colossus-Addon-Mod-Universal-Commercial-CAP-Fix?label=Release)](../../releases/latest)
[![Build](https://github.com/CAMTeam/Colossus-Addon-Mod-Universal-Commercial-CAP-Fix/actions/workflows/build.yml/badge.svg)](../../actions/workflows/build.yml)

</div>

---

## Table of contents

- [About](#about)
- [Variants](#variants)
- [Commercial CAP values](#commercial-cap-values)
- [Repository structure](#repository-structure)
- [File format](#file-format)
- [Building the .dat files](#building-the-dat-files)
- [Releases](#releases)
- [Changelog](CHANGELOG.md)
- [Requirements](#requirements)
- [Installation](#installation)
- [Contributing](#contributing)
- [Credits](#credits)
- [License](#license)

## About

**Colossus Addon Mod – Universal Commercial CAP Fix** is the zero-day patch that permanently fixes the Commercial CAP bug of the Real Highway (RHW, built on the game's *Dirty Road* network), which gives far too little commercial demand relief.

The fix is **universal**: it works with CAM, SPAM and vanilla games alike. Besides the RHW fix it can:

- let neighbour connections of **streets** and **one-way roads** create commercial demand;
- boost the demand created by **mass transit** connections (subway, elevated rail, railway, high-speed rail / monorail);
- give **water pipes** and **power lines** a small CAP reduction, for balance.

The fix is an **Exemplar Patch**: instead of replacing the whole Demand Simulator exemplar, it changes only the *Commercial Cap Relief for Connections* property, so it stays compatible with any RCI controller.

The player and modder documentation is online at **[camteam.github.io](https://camteam.github.io/docs/feature-guides/universal-cap-fix/)**; the readme in the release archive opens it.

This repository stores the content of the mod's `.dat` files as **plain text**, so every change can be reviewed, compared and tracked with Git instead of being hidden inside a binary package. The release archive is built automatically from these sources.

## Variants

The mod ships two variants: install **only one** of them.

| Variant | `.dat` file | Entries | Description |
|---|---|:---:|---|
| [Vanilla](0%20Universal%20Fixes/CAM_Universal_CAP_Fix_Vanilla) | `CAM_Universal_CAP_Fix_Vanilla.dat` | 1 | Closer to the original game, with the essential RHW fix. |
| [Radical](0%20Universal%20Fixes/CAM_Universal_CAP_Fix_Radical) | `CAM_Universal_CAP_Fix_Radical.dat` | 1 | Less car-centric: mass transit connections give much more CAP relief (railroad 60000, subway, light rail and monorail 80000, close to a highway), streets and one-way roads give some, water pipes and power lines take a little. |

## Commercial CAP values

Commercial CAP relief granted by each type of neighbour connection, as stored in the `.dat` files (property `0x4A1F38C5` of the Demand Simulator, `0xE7E2C2DB-0x4A1F3CE6`):

| # | Network | Vanilla | Radical |
|:---:|---|---:|---:|
| 1 | Road | 10000 | 10000 |
| 2 | Railroad | 10000 | 60000 |
| 3 | Elevated Highway | 100000 | 100000 |
| 4 | Street | 0 | 10000 |
| 5 | Pipe | 0 | -1000 |
| 6 | Power Line | 0 | -1000 |
| 7 | Avenue | 20000 | 20000 |
| 8 | Subway | 20000 | 80000 |
| 9 | Light Rail | 20000 | 80000 |
| 10 | Monorail | 20000 | 80000 |
| 11 | One-Way Road | 0 | 10000 |
| 12 | Real Highway (Dirty Road) | 50000 | 50000 |
| 13 | Ground Highway | 100000 | 100000 |

## Repository structure

Each `.dat` file is stored as a folder with the same name, with one subfolder per entry type. [`package/`](package) holds the files shipped as-is in the release archive, and [`tools/`](tools) contains the build scripts.

```text
.
├── 0 Universal Fixes/
│   ├── CAM_Universal_CAP_Fix_Vanilla/      → CAM/0 Universal Fixes/CAM_Universal_CAP_Fix_Vanilla.dat
│   │   ├── Cohort/                           Exemplar Patch cohort
│   │   └── DBPF.ini                          header dates of the released .dat
│   └── CAM_Universal_CAP_Fix_Radical/     → CAM/0 Universal Fixes/CAM_Universal_CAP_Fix_Radical.dat
│       ├── Cohort/
│       └── DBPF.ini
├── package/                                → copied unchanged into the release archive
│   └── readme_Colossus_Addon_Mod_Universal_CAP_Fixes.html   opens the online documentation
├── tools/
│   ├── build_dat.py                        builds the .dat files
│   └── make_package.py                     assembles the release folder
├── VERSION                                 release version (MAJOR.MINOR.PATCH)
└── .github/
    ├── workflows/                          build, release and sc4pac workflows
    └── dependabot.yml
```

Entry files are named `<Name> (0xGROUP-0xINSTANCE).txt`. Exemplar Patch cohorts are named after their Exemplar Name (`Patch: Universal CAP` → `Patch - Universal CAP (0xB03697D1-0x4A1F3CE6).txt`).

## File format

### Cohorts

Cohorts are stored as SC4 **text exemplars** (`CQZT1###`), the format used by Reader and iLive's Reader:

```text
CQZT1###
ParentCohort=Key:{0x00000000,0x00000000,0x00000000}
PropCount=0x00000003
0x00000020:{"Exemplar Name"}=String:1:{"Patch: Universal CAP"}
0x0062E78A:{"Exemplar Patch Targets"}=Uint32:2:{0xE7E2C2DB,0x4A1F3CE6}
0x4A1F38C5:{"Demand: Commercical Cap Relief for Connections"}=Float32:13:{10000,60000,100000,10000,-1000,-1000,20000,80000,80000,80000,10000,50000,100000}
```

`ParentCohort` gives the key of the parent cohort in the order **Group, Instance, Type**, the order used by text exemplars, not the Type, Group, Instance order of `.TGI` files. The build writes it to the binary entry as Type, Group, Instance. All entries here have no parent cohort (`0x00000000` three times).

Each property line follows the pattern `0xPROPERTYID:{"Name"}=Type:Reps:{values}`, where `Reps` is `0` for a single value and the number of values for a list.

- Property names come from [New_Properties.xml-patches](https://github.com/UlisseWolf/New_Properties.xml-patches).
- All values are written losslessly: converting a text file back to binary gives exactly the original entry, byte for byte.

### Exemplar Patch

The **Exemplar Patch Targets** property (`0x0062E78A`) lists the Group/Instance pair of the exemplar to modify, here the Demand Simulator (`0xE7E2C2DB-0x4A1F3CE6`). At load time the [Resource Loading Hooks DLL](https://github.com/0xC0000054/sc4-resource-loading-hooks) merges the cohort's properties into that exemplar, whichever RCI controller provides it.

### TGI files

Next to every entry there is a `.TGI` file with three lines: the **Type**, **Group** and **Instance** IDs of the entry inside the `.dat` package.

```text
05342861
B03697D1
4A1F3CE6
```

### DBPF.ini

Optional. It holds the `created` and `modified` dates (Unix time) written in the DBPF header, so that the build reproduces the released `.dat` files byte for byte. Without it the current time is used.

## Building the .dat files

### With the build script (recommended)

The [`tools/build_dat.py`](tools/build_dat.py) script assembles the `.dat` packages from the text sources. It needs only **Python 3.8+** and no extra modules.

```bash
# Build every .dat into ./build
python tools/build_dat.py

# Build a single .dat
python tools/build_dat.py "0 Universal Fixes/CAM_Universal_CAP_Fix_Vanilla"

# Build a single .dat to a custom path
python tools/build_dat.py "0 Universal Fixes/CAM_Universal_CAP_Fix_Vanilla" -o "out/CAM_Universal_CAP_Fix_Vanilla.dat"
```

The output goes to `build/CAM/`, the same layout as the release archive, so the `CAM` folder can be copied straight into the Plugins folder:

```text
build/CAM/0 Universal Fixes/
├── CAM_Universal_CAP_Fix_Radical.dat
└── CAM_Universal_CAP_Fix_Vanilla.dat
```

Like the released files, cohorts are QFS-compressed and listed in a Directory (DIR) entry. With the dates in `DBPF.ini`, the build reproduces a released `.dat` byte for byte from its sources.

To assemble the complete release folder (`CAM` plus the files of `package/`) in `release-package/`, run:

```bash
python tools/make_package.py
```

The script checks every file while building: a malformed line, a wrong `PropCount`, a value count that does not match `Reps` or a duplicate TGI stops the build with the file name and line number.

### Manually with Reader

1. Open **Reader** (or **iLive's Reader**) and create a new, empty file.
2. Right-click in the entry list and choose **Import File**.
3. Select an entry `.txt` file and give it the Type, Group and Instance listed in the matching `.TGI` file.
4. Repeat for every entry in the `.dat` folder.
5. Save the package with the original `.dat` name.

## Releases

The workflows in `.github/workflows` run only for the `master` branch:

- `build.yml` builds the `.dat` files and the release folder with `tools/make_package.py` on every push to `master`
  and every pull request into `master`, and keeps the folder as a workflow artifact. Work on `staging` is built when
  it is merged or proposed into `master`.
- `release.yml` runs for a `vMAJOR.MINOR.PATCH` tag (or `v4.1.0-rc.1` for a prerelease). It refuses tags on commits
  that are not in `master`, tags that do not match the [`VERSION`](VERSION) file and a release readme that does not
  show the same version. Then the reusable workflow of
  [sc4-dll-actions](https://github.com/memo33/sc4-dll-actions) builds
  `Colossus_Addon_Mod_-_Universal_Commercial_CAP_Fix.zip`, with the same layout as the hand-made archive
  (`Colossus Addon Mod - Universal Commercial CAP Fix/` with `CAM/` and the readme), attests the zip
  and the `.dat` files, and leaves them in a draft release.

To release, bump `VERSION` and the version in `package/readme_Colossus_Addon_Mod_Universal_CAP_Fixes.html`, merge `staging` into `master`, then tag the merge commit and push the tag:

```sh
git checkout master && git merge staging && git push origin master
git tag v4.0.0 && git push origin v4.0.0
```

Anyone can check a download:

```sh
gh attestation verify Colossus_Addon_Mod_-_Universal_Commercial_CAP_Fix.zip \
  --repo CAMTeam/Colossus-Addon-Mod-Universal-Commercial-CAP-Fix \
  --deny-self-hosted-runners --signer-repo memo33/sc4-dll-actions \
  --signer-digest c7aa3d2d748a9bd52a573a79f1f6ba78dde6f25f
```

Publishing the draft starts `sc4pac.yml`, which updates the package in an
[sc4pac](https://memo33.github.io/sc4pac/) channel with
[sc4pac-release-action](https://github.com/caspervg/sc4pac-release-action). It skips prereleases and is off until:

1. a fork of the channel exists (default `sebamarynissen/simtropolis-channel`),
2. the environment `sc4pac` (tags `v*` only) has the secret `SC4PAC_FORK_TOKEN`, a fine-grained token with
   *Contents: Read and write* on that fork,
3. the repository variable `SC4PAC_ASSET_ID` names the release zip's asset in the channel (`SC4PAC_CHANNEL` for
   another channel).

Dependabot proposes updates of the actions to `master` once a month.

## Requirements

> [!WARNING]
> From version 2.5 onward, Colossus Addon Mod works **only with the digital version (1.1.641) of SimCity 4** on Microsoft Windows and Linux. On other systems the mod may malfunction and no support is provided.

| Dependency | Purpose |
|---|---|
| [Resource Loading Hooks DLL](https://community.simtropolis.com/files/file/36242-resource-loading-hooks-dll-for-simcity-4/) | Required to run Exemplar Patch |

No other dependencies are required.

## Installation

1. Download the latest archive from [Releases](../../releases/latest), or build the files with `python tools/make_package.py` (see [Building the .dat files](#building-the-dat-files)). The mod can also be installed with [sc4pac](https://memo33.github.io/sc4pac/).
2. Extract (or copy) the `CAM` folder into `Documents\SimCity 4\Plugins` (or the equivalent folder if you use a custom Plugins location).
3. Delete either `CAM_Universal_CAP_Fix_Radical.dat` or `CAM_Universal_CAP_Fix_Vanilla.dat`, keeping the variant you want.
4. If you are updating from the hand-made archive, also delete `CAM_Universal_CAP_Fix._Radical.dat` (the old name of the Radical variant).

> [!IMPORTANT]
> Keep only **one** variant in your plugins.

## Contributing

Bug reports and suggestions are welcome through [Issues](../../issues). For changes:

1. Fork the repository and create a branch from `staging`.
2. Edit the text cohorts, keeping the `CQZT1###` format and the matching `.TGI` files. If you change the CAP values, update the table above and the [online documentation](https://github.com/CAMTeam/camteam.github.io) too.
3. Run `python tools/build_dat.py` to make sure everything still builds, and test the result in game.
4. Open a pull request against `staging` that describes what changes in the game and why.

## Credits

Colossus Addon Mod is developed by the **CAM Team**. The following SimCity 4 community members contributed models, textures and modding support:

Ulisse Wolf · Tyberius06 · Cyclone Boom · CorinaMarie · InvisiChem · Indisguise · BarbyW · Wouanagaine · JMyers2043 · Shoreman905 · Rayden · MAS71 · Jplumbley · Andreas · Callagrafx · Tropod · RippleJet · Tag one · Memo33 · Dragonsteincole · xBlaze89x · paeng · Pegasus · hugues aroux

Package assembled by **Ulisse Wolf**. Special thanks to the staff of SC4Evermore and Simtropolis, to the SimCity 4 community and to Maxis.

## License

This project is licensed under the **GNU Lesser General Public License v2.1** — see the [LICENSE](LICENSE) file for details.

SimCity 4 is a trademark of Electronic Arts Inc. This project is not affiliated with or endorsed by Electronic Arts or Maxis.
