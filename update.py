#!/usr/bin/env python3
"""Download package assets from configured GitHub Releases and index them."""

import json
from pathlib import Path
import re
import shutil
import subprocess
import sys

ROOT = Path(__file__).resolve().parent
BUILD = ROOT / 'build'


def command(*args):
    return subprocess.check_output(args, text=True)


def latest_release(repository, pattern):
    matcher = re.compile(pattern)
    pages = json.loads(command('gh', 'api', '--paginate', '--slurp', f'repos/{repository}/releases'))
    releases = [release for page in pages for release in page
                if not release['draft'] and not release['prerelease']
                and matcher.fullmatch(release['tag_name'])]
    if not releases:
        raise ValueError(f'No matching stable release found in {repository}')
    return max(releases, key=lambda release: (release['published_at'], release['id']))


def select_packages(config, releases):
    selected = []
    seen = set()
    for source in config['packages']:
        package_name = source.get('package_name')
        if not package_name:
            raise ValueError(f'Missing package_name for {source["repository"]}')
        release = releases[source['repository']]
        matcher = re.compile(source['asset_pattern'])
        matches = [asset for asset in release['assets'] if matcher.fullmatch(asset['name'])]
        if len(matches) != 1:
            raise ValueError(
                f'Expected one {package_name} asset in {source["repository"]} '
                f'{release["tag_name"]}, found {len(matches)}')
        asset = matches[0]
        if asset['name'] in seen:
            raise ValueError(f'Duplicate package asset name: {asset["name"]}')
        digest = asset.get('digest', '')
        if not re.fullmatch(r'sha256:[0-9a-f]{64}', digest):
            raise ValueError(f'Missing GitHub SHA256 digest: {asset["name"]}')
        seen.add(asset['name'])
        selected.append({
            'repository': source['repository'],
            'package_name': package_name,
            'tag': release['tag_name'],
            'release_id': release['id'],
            'name': asset['name'],
            'url': asset['browser_download_url'],
            'sha256': digest.removeprefix('sha256:'),
        })
    if not selected:
        raise ValueError('No package assets matched the configuration')
    return selected


def reset_build():
    BUILD.mkdir(exist_ok=True)
    for path in (BUILD / 'packages', BUILD / 'previous'):
        if path.exists():
            shutil.rmtree(path)
    for pattern in ('aevre.db', 'aevre.db.tar.gz', 'aevre.files', 'aevre.files.tar.gz'):
        path = BUILD / pattern
        if path.exists():
            path.unlink()
    (BUILD / 'packages').mkdir()


def download_packages(config):
    releases = {source['repository']: latest_release(source['repository'], source['tag_pattern'])
                for source in config['packages']}
    packages = select_packages(config, releases)
    manifest = {'packages': packages}
    (BUILD / 'release.json').write_text(json.dumps(manifest, indent=2) + '\n')
    for package in packages:
        target = BUILD / 'packages' / package['name']
        subprocess.run([
            'curl', '--fail', '--location', '--silent', '--show-error',
            package['url'], '--output', str(target),
        ], check=True)
        digest = command('sha256sum', str(target)).split()[0]
        if digest != package['sha256']:
            raise ValueError(f'SHA256 mismatch for {package["name"]}')
    return manifest


def build_database():
    database = BUILD / 'aevre.db.tar.gz'
    packages = sorted((BUILD / 'packages').glob('*.pkg.tar.*'))
    if not packages:
        raise ValueError('No downloaded package assets')
    subprocess.run(['repo-add', str(database), *map(str, packages)], check=True)
    for link, archive in (('aevre.files', 'aevre.files.tar.gz'), ('aevre.db', 'aevre.db.tar.gz')):
        target = BUILD / link
        if not target.exists() and not target.is_symlink():
            target.symlink_to(archive)


def main():
    config = json.loads((ROOT / 'packages.json').read_text())
    reset_build()
    manifest = download_packages(config)
    if '--download-only' not in sys.argv[1:]:
        build_database()
    print(json.dumps(manifest))


if __name__ == '__main__':
    main()
