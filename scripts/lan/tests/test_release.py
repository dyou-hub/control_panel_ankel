import argparse
import contextlib
import importlib.util
import io
import json
from pathlib import Path
import struct
import tempfile
import unittest
from unittest import mock
import zipfile


spec = importlib.util.spec_from_file_location('lan_release', Path(__file__).parents[1] / 'release.py')
release = importlib.util.module_from_spec(spec)
spec.loader.exec_module(release)


class ReleasePackagingTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory(prefix='lan-release-tests-')
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name)
        self.commit = 'a' * 40
        self.windows = self.root / 'windows'
        (self.windows / 'data/flutter_assets').mkdir(parents=True)
        # Structural packaging fixtures only; never exported as application builds.
        header = bytearray(64)
        header[:2] = b'MZ'
        struct.pack_into('<I', header, 60, 64)
        (self.windows / 'rustdesk.exe').write_bytes(header + b'PE\0\0\x64\x86TEST FIXTURE')
        (self.windows / 'flutter_windows.dll').write_bytes(b'TEST FIXTURE')
        (self.windows / 'librustdesk.dll').write_bytes(b'TEST FIXTURE')
        (self.windows / 'data/flutter_assets/asset.txt').write_text('test', encoding='utf-8')
        info = release.build_info('windows-x64', self.commit, 'release')
        info['files'] = {p.relative_to(self.windows).as_posix(): release.sha256(p)
                         for p in release.windows_files(self.windows)}
        release.write_json(self.windows / 'build-info.json', info)
        self.apk = self.root / 'app.apk'
        with zipfile.ZipFile(self.apk, 'w') as archive:
            archive.writestr('AndroidManifest.xml', 'TEST FIXTURE')
            archive.writestr('lib/arm64-v8a/librustdesk.so', 'TEST FIXTURE')
        info = release.build_info('android-arm64', self.commit, 'release')
        info.update(sha256=release.sha256(self.apk), debuggable=False, certificate_sha256='b' * 64)
        release.write_json(self.apk.with_suffix('.build.json'), info)
        self.installer = self.root / 'setup.msi'
        self.installer.write_bytes(bytes.fromhex('d0cf11e0a1b11ae1') + b'TEST FIXTURE')
        self.source = self.root / 'source.zip'
        with zipfile.ZipFile(self.source, 'w') as archive:
            for name in ('Cargo.toml', 'src/lan_only.rs', 'libs/hbb_common/src/lib.rs'):
                archive.writestr(name, 'TEST FIXTURE')
        self.args = argparse.Namespace(windows=self.windows, android=self.apk, installer=self.installer,
                                       source=self.source, output=self.root / 'output', commit=self.commit)

    def assemble(self):
        with contextlib.redirect_stdout(io.StringIO()):
            release.assemble(self.args)

    def test_separates_platforms_and_provides_source_and_checksums(self):
        self.assemble()
        folder = self.args.output / release.CONFIG['version']
        self.assertTrue((folder / 'Windows/Portable/rustdesk.exe').is_file())
        self.assertEqual(len(list((folder / 'Windows/Installer').glob('*.msi'))), 1)
        self.assertEqual(len(list((folder / 'Android').glob('*.apk'))), 1)
        self.assertEqual(len(list((folder / 'Source').glob('*.zip'))), 1)
        self.assertFalse(list(folder.glob('*.exe')))
        self.assertFalse(list(folder.glob('*.apk')))
        self.assertTrue((folder / 'INSTALLATION.md').is_file())
        for line in (folder / 'SHA256SUMS.txt').read_text(encoding='utf-8').splitlines():
            digest, name = line.split('  ', 1)
            self.assertEqual(release.sha256(folder / name), digest)
        with zipfile.ZipFile(next(self.args.output.glob('*-release.zip'))) as archive:
            self.assertIn('Windows/Portable/rustdesk.exe', archive.namelist())
            self.assertIn('release-manifest.json', archive.namelist())

    def test_refuses_validation_builds_and_mismatched_source_commits(self):
        path = self.windows / 'build-info.json'
        original = json.loads(path.read_text(encoding='utf-8'))
        for field, value in (('build_mode', 'validation'), ('source_commit', 'c' * 40)):
            with self.subTest(field=field):
                release.write_json(path, {**original, field: value})
                with self.assertRaisesRegex(ValueError, 'metadata'):
                    self.assemble()
                self.assertFalse(self.args.output.exists())

    def test_refuses_payload_changes_after_verification(self):
        with self.apk.open('ab') as stream:
            stream.write(b'changed')
        with self.assertRaisesRegex(ValueError, 'Android payload changed'):
            self.assemble()
        self.assertFalse(self.args.output.exists())

    def test_refuses_debuggable_android_packages(self):
        path = self.apk.with_suffix('.build.json')
        info = json.loads(path.read_text(encoding='utf-8'))
        info['debuggable'] = True
        release.write_json(path, info)
        with self.assertRaisesRegex(ValueError, 'debuggable'):
            self.assemble()
        self.assertFalse(self.args.output.exists())

    def test_checks_arm64_split_apk_version_code(self):
        args = argparse.Namespace(apk=self.apk, build_tools=self.root, commit=self.commit, mode='release')
        signer = 'Signer #1 certificate SHA-256 digest: ' + 'b' * 64
        for code in (2073, 73, 1073, 2074):
            with self.subTest(version_code=code), mock.patch.object(release.subprocess, 'run') as run:
                badging = f"package: name='com.carriez.flutter_hbb' versionCode='{code}' versionName='1.5.5'"
                run.side_effect = [mock.Mock(stdout=signer), mock.Mock(stdout=badging)]
                if code == 2073:
                    release.stamp_android(args)
                    self.assertFalse(json.loads(self.apk.with_suffix('.build.json').read_text())['debuggable'])
                else:
                    with self.assertRaisesRegex(ValueError, 'version code'):
                        release.stamp_android(args)

    def test_accepts_sdk_range_signer_labels_and_refuses_conflicting_certificates(self):
        args = argparse.Namespace(apk=self.apk, build_tools=self.root, commit=self.commit, mode='release')
        certificate = 'b' * 64
        line = 'Signer (minSdkVersion=24, maxSdkVersion=32) certificate SHA-256 digest: ' + certificate
        badging = "package: name='com.carriez.flutter_hbb' versionCode='2073' versionName='1.5.5'"
        for output in (line, 'V2 Signer: certificate SHA-256 digest: ' + certificate):
            with self.subTest(signer=output.split('certificate')[0]), mock.patch.object(release.subprocess, 'run') as run:
                run.side_effect = [mock.Mock(stdout=output), mock.Mock(stdout=badging)]
                release.stamp_android(args)
        self.assertEqual(json.loads(self.apk.with_suffix('.build.json').read_text())['certificate_sha256'], certificate)
        with mock.patch.object(release.subprocess, 'run') as run:
            run.side_effect = [mock.Mock(stdout=line + '\nSigner #1 certificate SHA-256 digest: ' + 'c' * 64), mock.Mock(stdout=badging)]
            with self.assertRaisesRegex(ValueError, 'signing certificate'):
                release.stamp_android(args)


if __name__ == '__main__':
    unittest.main()
