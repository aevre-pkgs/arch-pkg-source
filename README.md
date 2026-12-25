# Aevre Arch package source

Personal pacman repository for packages built and published by the software repositories in the `aevre-pkgs` GitHub organization. This repository only discovers package Release assets, downloads and verifies them, maintains the shared pacman database, and mirrors the current package assets into one rolling Release. It does not build software packages.

## Use

Add this section to `/etc/pacman.conf`.

```ini
[aevre]
SigLevel = Optional TrustAll
Server = https://github.com/aevre-pkgs/arch-pkg-source/releases/download/pacman-repo
```

Then install with a full system upgrade.

```sh
sudo pacman -Syu maple-mono-nf-cn-custom
```

The repository database and packages are unsigned. Keep `SigLevel` scoped to this repository. HTTPS and release SHA256 values protect transport and update ingestion, while pacman itself does not authenticate the publisher. The source uses one rolling `pacman-repo` Release.

## Package publisher contract

Each software repository builds its own Arch package and attaches the versioned `.pkg.tar.zst` to the matching stable GitHub Release. The package filename must be unique across this repository. Releases should be immutable after publication and provide a GitHub SHA256 asset digest.

`packages.json` registers each software repository, its accepted stable tag pattern, package name, and package asset filename pattern. The scheduled workflow checks all registered repositories every six hours. It downloads matching assets, verifies SHA256 against GitHub's Release asset digest, merges them into `aevre.db` and `aevre.files`, and publishes the package assets and updated indexes. It never builds software.

Adding software means adding another entry to `packages.json` and publishing compliant packages from that software's own repository. The rolling Release removes old package assets after the current package and database have uploaded successfully. The package filename must include its version so clients with cached databases can still download their selected version. Updates to one registered package do not remove the others.

The repository index updater is serialized to prevent two concurrent runs from publishing inconsistent indexes. A manual workflow dispatch performs the same discovery and update. The source repository never runs `makepkg` and never rebuilds a software package. It only downloads the already-built package asset from the software Release, verifies it, and runs `repo-add`.

## Maple Mono

`aevre-pkgs/maple-font` builds `maple-mono-nf-cn-custom` from its generated NF-CN TTFs, then attaches the Arch package and its generated PKGBUILD to the same custom font Release. The source repository discovers that package using its entry in `packages.json`.

## Maintenance

See [MAINTAINING.md](MAINTAINING.md) for the package publisher contract, adding software, Maple Mono release flow, source updates, rollback handling, and troubleshooting.

## Local checks

```sh
python -m unittest discover -s tests
```

On an Arch host, `python update.py` downloads and verifies registered packages and updates a local database. It requires `gh`, `curl`, `sha256sum`, and `repo-add`. Use `python update.py --download-only` to test collection without generating the database.
