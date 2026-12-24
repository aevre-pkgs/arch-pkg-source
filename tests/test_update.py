import importlib.util
from pathlib import Path
import unittest

spec = importlib.util.spec_from_file_location('update', Path(__file__).resolve().parents[1] / 'update.py')
update = importlib.util.module_from_spec(spec)
spec.loader.exec_module(update)


class ReleaseTests(unittest.TestCase):
    def test_stable_custom_release_selection(self):
        def release(tag, date, **flags):
            return dict(id=1, tag_name=tag, published_at=date, draft=False,
                        prerelease=False) | flags

        valid = release('v8.1.2-custom-1234abcd', '2026-12-24T04:00:00Z')
        releases = [valid,
                    release('v8.1.2-custom-abcdef12', '2026-12-24T05:00:00Z', draft=True),
                    release('v8.1.2-custom-abcdef13', '2026-12-24T05:00:00Z', prerelease=True),
                    release('cjk-base', '2026-12-24T05:00:00Z'),
                    release('v9.0-beta-custom-1234abcd', '2026-12-24T05:00:00Z'),
                    release('v7.9-custom-3f5e24f3', '2026-12-23T04:00:00Z')]
        self.assertEqual(update.select_release(releases), valid)

    def test_no_candidate_fails(self):
        with self.assertRaises(ValueError):
            update.select_release([])

    def test_all_sixteen_styles_are_unique(self):
        self.assertEqual(len(set(update.STYLES)), 16)


if __name__ == '__main__':
    unittest.main()
