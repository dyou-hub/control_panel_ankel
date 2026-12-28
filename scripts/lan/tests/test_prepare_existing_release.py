import importlib.util
import json
from pathlib import Path
import sys
import unittest

import test_release as fixtures


sys.path.insert(0, str(Path(__file__).parents[1]))
spec = importlib.util.spec_from_file_location('prepare_existing', Path(__file__).parents[1] / 'prepare-existing-release.py')
existing = importlib.util.module_from_spec(spec)
spec.loader.exec_module(existing)


class ExistingReleaseTests(unittest.TestCase):
    def setUp(self):
        self.fixture = fixtures.ReleasePackagingTests()
        self.fixture.setUp()
        self.addCleanup(self.fixture.doCleanups)
        info_path = self.fixture.apk.with_suffix('.build.json')
        info = json.loads(info_path.read_text())
        info['certificate_sha256'] = existing.CERTIFICATE
        fixtures.release.write_json(info_path, info)
        self.fixture.assemble()
        self.output = self.fixture.root / 'publish-assets'

    def test_reuses_original_installers_bundle_and_source_with_flat_checksums(self):
        existing.prepare(self.fixture.args.output, self.output, self.fixture.commit, {'source_run': 6})
        for file in self.output.iterdir():
            self.assertNotEqual(file.stat().st_size, 0)
        self.assertEqual(next(self.output.glob('*.msi')).read_bytes(), self.fixture.installer.read_bytes())
        self.assertEqual(next(self.output.glob('*.apk')).read_bytes(), self.fixture.apk.read_bytes())
        self.assertEqual(next(self.output.glob('*-source.zip')).read_bytes(), self.fixture.source.read_bytes())
        self.assertEqual(next(self.output.glob('*-release.zip')).read_bytes(), next(self.fixture.args.output.glob('*-release.zip')).read_bytes())
        for line in (self.output / 'SHA256SUMS.txt').read_text().splitlines():
            digest, filename = line.split('  ', 1)
            self.assertEqual(existing.sha256(self.output / filename), digest)

    def test_refuses_changed_payload_before_preparing_uploads(self):
        stage = self.fixture.args.output / existing.CONFIG['version']
        with next((stage / 'Android').glob('*.apk')).open('ab') as stream:
            stream.write(b'changed')
        with self.assertRaisesRegex(ValueError, 'hash mismatch'):
            existing.prepare(self.fixture.args.output, self.output, self.fixture.commit, {})
        self.assertFalse(self.output.exists())


if __name__ == '__main__':
    unittest.main()
