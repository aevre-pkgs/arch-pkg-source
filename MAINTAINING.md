# Maintaining the Aevre Arch package source

This repository is the package index and distribution layer for the `aevre-pkgs` organization. Software repositories build their own Arch packages and publish them in their own GitHub Releases. This repository downloads the selected package assets, verifies them, creates the pacman database, and mirrors the current package set into one rolling `pacman-repo` Release.

The source repository never runs `makepkg` for a software package.

## Repository roles

| Repository                   | Responsibility                                                                                                                                |
| ---------------------------- | --------------------------------------------------------------------------------------------------------------------------------------------- |
| `aevre-pkgs/maple-font`      | Build Maple Mono fonts and the `maple-mono-nf-cn-custom` Arch package. Publish both in the custom font Release.                               |
| `aevre-pkgs/arch-pkg-source` | Discover package Releases, verify and download package assets, generate `aevre.db` and `aevre.files`, and publish the rolling pacman Release. |

The client source is:

```ini
[aevre]
SigLevel = Optional TrustAll
Server = https://github.com/aevre-pkgs/arch-pkg-source/releases/download/pacman-repo
```

The repository is currently unsigned. Keep `SigLevel = Optional TrustAll` scoped to `[aevre]`.

## Publisher contract

Every software repository registered in `packages.json` must satisfy all of these requirements.

1. Build a valid `.pkg.tar.zst` with `makepkg` in the software repository.
2. Attach exactly one package asset matching that entry's `asset_pattern` to the latest stable Release.
3. Use a versioned package filename containing the package version and `pkgrel`.
4. Publish the Release as non-draft and non-prerelease.
5. Keep the package asset immutable after publication.
6. Make sure GitHub reports a SHA256 asset digest.
7. Use a package filename that is unique across the whole source repository.

The source updater selects the newest stable Release matching each entry's `tag_pattern`. If that Release has no matching package, or has more than one matching package, the update fails instead of silently indexing an older or ambiguous asset.

## Registering another software package

Edit `packages.json` and add one object to `packages`.

```json
{
  "repository": "aevre-pkgs/example-app",
  "package_name": "example-app",
  "tag_pattern": "^v[0-9]+\\.[0-9]+(?:\\.[0-9]+)?$",
  "asset_pattern": "^example-app-[0-9][A-Za-z0-9._+-]*-[0-9]+-x86_64\\.pkg\\.tar\\.zst$"
}
```

Use a tag pattern that accepts only the stable Releases for that software. Keep the asset pattern strict enough to match exactly one package in the selected Release. Set `arch` and the architecture portion of the pattern to match the package that the software repository actually publishes. For an `any` package, use `-any` instead of `-x86_64`.

Before pushing the registration.

```sh
python -m unittest discover -s tests
python update.py --download-only
```

The local download-only check requires `gh`, an authenticated GitHub CLI session, `curl`, and `sha256sum`. It downloads package assets into the ignored `build/packages/` directory and checks each download against GitHub's Release digest.

After the software Release is published, push the `packages.json` change to `main`. The workflow will discover it on the next scheduled run or can be started manually.

## Maintaining Maple Mono

The Maple repository has two related workflows.

1. `build-release.yml` builds the customized fonts from the exact upstream source and publishes the custom font Release.
2. `arch-package.yml` runs after a successful custom font build, downloads the NF-CN TTF assets from that Release, builds the Arch package, and attaches the package and generated `PKGBUILD` to the same Release.

To build a known upstream version manually.

```sh
gh workflow run build-release.yml \
  --repo aevre-pkgs/maple-font \
  --ref custom \
  -f tag=v7.9
```

For an existing custom font Release, the package workflow can be run directly.

```sh
gh workflow run arch-package.yml \
  --repo aevre-pkgs/maple-font \
  --ref custom \
  -f tag=v7.9-custom-eeb4099b
```

The Maple package workflow expects 16 NF-CN static TTF styles and publishes one package asset. It removes previous generated Maple package assets from that font Release before attaching the newly built package. The package version contains the upstream version and custom configuration identifier, for example `7.9.reeb4099b-1`.

Do not publish a custom font Release without its Arch package if that Release is intended to be the newest stable Release. The source updater always examines the newest matching stable Release.

## Updating the pacman source

The source workflow is `.github/workflows/update-packages.yml`. It runs every six hours and supports manual dispatch.

```sh
gh workflow run update-packages.yml \
  --repo aevre-pkgs/arch-pkg-source \
  --ref main
```

The workflow performs these steps.

1. Run the unit tests.
2. Select the newest matching stable Release for every `packages.json` entry.
3. Download the already-built `.pkg.tar.zst` assets.
4. Verify each download against the GitHub asset SHA256 digest.
5. Run `repo-add` inside `archlinux:base-devel`.
6. Compare the collected `release.json` with the current source Release.
7. Upload the current package assets, `aevre.db`, `aevre.files`, and `release.json` when the package set changed.
8. Delete old package and generated `PKGBUILD` assets after the new assets have uploaded.

The workflow uses one serialized concurrency group, so two updates cannot publish competing databases at the same time. The Release is deliberately rolling. It contains the current package from each registered software repository and the current indexes, rather than an archive of every package version.

## Local database generation

On an Arch host, run the complete local flow.

```sh
python -m unittest discover -s tests
python update.py
```

`update.py` downloads the current package set. The workflow then runs the equivalent of:

```sh
repo-add build/aevre.db.tar.gz build/packages/*.pkg.tar.zst
cp build/aevre.db.tar.gz build/aevre.db
cp build/aevre.files.tar.gz build/aevre.files
```

Inspect the generated package metadata with:

```sh
pacman -Qp build/packages/*.pkg.tar.zst
```

Use `python update.py --download-only` when database generation is unnecessary.

## Release cleanup and cached clients

The rolling Release removes obsolete package assets after uploading the replacement package and indexes. This keeps storage bounded to the current package set, but a client with an old cached database may request a package filename that has already been removed.

Refresh the database before installing after a source update.

```sh
sudo pacman -Syyu
```

If a client reports a missing package file, remove the stale source database cache and refresh again.

```sh
sudo rm -f /var/lib/pacman/sync/aevre.db
sudo pacman -Syyu
```

Do not delete `aevre.db`, `aevre.files`, or the current package assets manually while an update is running. The workflow uploads the replacement index before removing obsolete package assets.

## Troubleshooting

### No matching package asset

Check the newest stable Release selected by the entry in `packages.json`.

```sh
gh api --paginate --slurp repos/aevre-pkgs/maple-font/releases \
  --jq 'add | .[] | select(.draft == false and .prerelease == false) | [.tag_name, .published_at] | @tsv'
```

Then inspect its package assets.

```sh
gh release view <tag> \
  --repo aevre-pkgs/maple-font \
  --json assets \
  --jq '.assets[].name'
```

A missing or ambiguous package asset must be fixed in the software repository. Do not weaken the source `asset_pattern` to hide a bad Release.

### Workflow failed after a new software Release

Run the source workflow manually after confirming that the software Release is published and its package asset has a SHA256 digest.

```sh
gh workflow run update-packages.yml \
  --repo aevre-pkgs/arch-pkg-source \
  --ref main
```

Inspect the run.

```sh
gh run list \
  --repo aevre-pkgs/arch-pkg-source \
  --workflow update-packages.yml \
  --limit 5
```

### Rolling Release assets are inconsistent

Inspect the Release assets.

```sh
gh release view pacman-repo \
  --repo aevre-pkgs/arch-pkg-source \
  --json assets
```

Rerun the source workflow. It recreates the database from the configured current package set and removes obsolete package assets after publishing. If the Release itself was deleted, the next successful run recreates it.

### Package metadata is wrong

Fix the PKGBUILD and package workflow in the software repository. Rebuild the package and publish a new immutable software Release. The source repository does not alter package metadata and should not be used to patch a broken package.

## Change checklist

Before merging maintenance changes.

- Confirm the software Release tag and package asset pattern.
- Confirm exactly one package asset matches each `packages.json` entry.
- Run `python -m unittest discover -s tests`.
- Run `python update.py --download-only` when changing package discovery.
- Validate YAML and shell syntax for workflow changes.
- Check `git diff --check`.
- Manually dispatch the source workflow when a new package contract needs immediate validation.
- Verify the final `pacman-repo` Release contains one current package per registered software, `aevre.db`, `aevre.files`, and `release.json`.
