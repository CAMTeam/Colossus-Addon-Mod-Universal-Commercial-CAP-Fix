# Changelog

## 4.0.0

### Fixed

- **Build script:** `tools/build_dat.py` now reads the `ParentCohort` key of text exemplars in the order Group, Instance, Type, the order used by text exemplars, and writes it to the binary entry as Type, Group, Instance. Before, it assumed Type, Group, Instance in the text too. No released file is affected, because no entry has a parent cohort: the `.dat` files are the same as in 2.1.0.

## 2.1.0

First version published from this repository, based on the hand-made `Colossus_Addon_Mod_-_Universal_Commercial_CAP_Fix.zip` archive.

### Fixed

- **Vanilla variant:** the CAP relief of Road connections was `100000`, ten times the value given in the readme and used by the game. It is now `10000`.
- **Radical variant:** the file is renamed from `CAM_Universal_CAP_Fix._Radical.dat` to `CAM_Universal_CAP_Fix_Radical.dat`. When updating, delete the old file, or both variants stay loaded.

### Changed

- **Radical variant:** more weight to public transport. The CAP relief of neighbour connections rises from 40000 to 60000 for railroads and to 80000 for subway, light rail and monorail (from 30000 / 30000 / 40000), close to the 100000 of highways and above the 50000 of the Real Highway. Road networks are unchanged.
- The readme in the archive now opens the [online documentation](https://camteam.github.io/docs/feature-guides/universal-cap-fix/); `readme.css` is removed.

### Added

- The source is kept as text on GitHub, and releases are built and attested by GitHub Actions. The mod is released under the LGPL-2.1.
