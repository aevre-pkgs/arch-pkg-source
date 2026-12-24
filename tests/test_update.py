import importlib.util
from pathlib import Path
import unittest

spec = importlib.util.spec_from_file_location('update', Path(__file__).resolve().parents[1] / 'update.py')
update = importlib.util.module_from_spec(spec)
spec.loader.exec_module(update)


class ReleaseTests(unittest.TestCase):
    def test_latest_release_filters_drafts_prereleases_and_tags(self):
        def release(tag, date, **flags):
            return {'id': 1, 'tag_name': tag, 'published_at': date,
                    'draft': False, 'prerelease': False} | flags

        valid = release('v8.1-custom-1234abcd', '2026-12-24T04:00:00Z')
        releases = [valid,
                    release('v8.2-custom-abcdef12', '2026-12-24T05:00:00Z', draft=True),
                    release('v8.3-custom-abcdef13', '2026-12-24T06:00:00Z', prerelease=True),
                    release('cjk-base', '2026-12-24T07:00:00Z'),
                    release('v9.0-beta-custom-1234abcd', '2026-12-24T08:00:00Z'),
                    release('v7.9-custom-3f5e24f3', '2026-12-23T04:00:00Z')]
        selected = max([r for r in releases if not r['draft'] and not r['prerelease']
                        and update.re.fullmatch(r'v\d+\.\d+(?:\.\d+)?-custom-[0-9a-f]{8,40}', r['tag_name'])],
                       key=lambda r: (r['published_at'], r['id']))
        self.assertEqual(selected, valid)

    def test_package_selection_keeps_multiple_repositories(self):
        config = {'packages': [
            {'repository': 'org/one', 'package_name': 'one', 'asset_pattern': r'^one-.*\.pkg\.tar\.zst$'},
            {'repository': 'org/two', 'package_name': 'two', 'asset_pattern': r'^two-.*\.pkg\.tar\.zst$'}]}
        releases = {repo: {'id': index, 'tag_name': 'v1', 'assets': [
            {'name': f'{name}-1-any.pkg.tar.zst', 'digest': 'sha256:' + 'a' * 64,
             'browser_download_url': f'https://example.test/{name}'}]}
                    for index, (repo, name) in enumerate([('org/one', 'one'), ('org/two', 'two')])}
        self.assertEqual([p['repository'] for p in update.select_packages(config, releases)],
                         ['org/one', 'org/two'])

    def test_duplicate_asset_names_fail(self):
        config = {'packages': [
            {'repository': 'org/one', 'package_name': 'one', 'asset_pattern': r'^same$'},
            {'repository': 'org/two', 'package_name': 'two', 'asset_pattern': r'^same$'}]}
        releases = {repo: {'id': 1, 'tag_name': 'v1', 'assets': [
            {'name': 'same', 'digest': 'sha256:' + 'b' * 64,
             'browser_download_url': f'https://example.test/{repo}'}]}
                    for repo in ('org/one', 'org/two')}
        with self.assertRaises(ValueError):
            update.select_packages(config, releases)


if __name__ == '__main__':
    unittest.main()
