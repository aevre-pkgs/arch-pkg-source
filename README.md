# Aevre packages

Personal pacman binary repository for Arch Linux, hosted on GitHub Releases.

Currently includes `maple-mono-nf-cn-custom`, the customized Maple Mono Nerd Font with Simplified Chinese coverage. All 16 static weights and italic styles are packaged from `aevre/maple-font` releases.

## Use

Add the following to `/etc/pacman.conf`.

```ini
[aevre]
SigLevel = Optional TrustAll
Server = https://github.com/aevre/aevre-packages/releases/download/pacman-repo
```

Install with a full system upgrade.

```sh
sudo pacman -Syu maple-mono-nf-cn-custom
```

Packages and repository metadata are currently unsigned. The repository-specific `SigLevel` allows unsigned packages over GitHub HTTPS. Keep it scoped to `[aevre]`.

## Automatic updates

The workflow runs every six hours and supports manual dispatch. It selects the newest published, non-draft, non-prerelease tag matching `v<version>-custom-<commit>` from `aevre/maple-font`.

`update.py` checks that all 16 font assets exist, pins their SHA256 values from the release manifest, compares GitHub asset digests when available, and pins the matching upstream OFL license to an immutable source commit. `makepkg` verifies every source checksum before packaging.

The package version includes the font release timestamp, for example `7.9.r20261224040222-1`. A new configuration release of the same font version therefore upgrades normally. The package uploads before the database, and older package files remain available for clients with cached databases. The fixed `pacman-repo` release holds `aevre.db`, `aevre.files`, versioned packages, the current generated `PKGBUILD`, and `release.json`. GitHub Release asset replacement has a short availability gap during database updates.

A font release must be published before this repository can package it. Local configuration commits in `maple-font` are only picked up after a new font Release exists.

## Local validation

On Arch Linux with `gh`, `python`, `base-devel`, and GitHub CLI authentication available.

```sh
python -m unittest discover -s tests
python update.py
cd build
makepkg --noconfirm
repo-add aevre.db.tar.gz ./*.pkg.tar.zst
```

Generated recipes and build outputs live in ignored `build/`. The workflow builds inside the official `archlinux:base-devel` container and needs only the built-in `GITHUB_TOKEN` with `contents: write` for publishing.
