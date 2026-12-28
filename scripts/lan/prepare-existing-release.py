"""Verify an existing Actions release bundle without rebuilding its applications."""

import argparse
import hashlib
import json
from pathlib import Path, PurePosixPath
import re
import shutil
import zipfile

from release import CONFIG, checked_info, sha256, windows_files


CERTIFICATE = '284aa8d7cf12c3bff4706dc206388d61afb063a57c46a727a7bd4778dba3d48b'


def checked_path(root, relative):
    path = PurePosixPath(relative)
    if path.is_absolute() or '..' in path.parts or '\\' in relative or ':' in relative:
        raise ValueError('Unsafe release path')
    target = root.joinpath(*path.parts)
    if not target.resolve().is_relative_to(root.resolve()) or target.is_symlink():
        raise ValueError('Unsafe release path')
    return target


def prepare(artifact, output, commit, provenance):
    if not re.fullmatch(r'[0-9a-f]{40}', commit):
        raise ValueError('An exact application source commit is required')
    if output.exists():
        raise ValueError('Use a fresh release asset directory')
    stage = artifact / CONFIG['version']
    info = checked_info(stage / 'release-manifest.json', 'windows-and-android', commit)
    if info.get('android_certificate_sha256') != CERTIFICATE:
        raise ValueError('Unexpected Android release signing certificate')
    if info.get('device_acceptance') != 'pending':
        raise ValueError('Unexpected device acceptance record')
    expected_files = set(info['files']) | {'release-manifest.json', 'SHA256SUMS.txt'}
    actual_files = {path.relative_to(stage).as_posix() for path in stage.rglob('*') if path.is_file()}
    if actual_files != expected_files:
        raise ValueError('Unexpected release payload file list')
    for relative, expected in info['files'].items():
        if sha256(checked_path(stage, relative)) != expected:
            raise ValueError('Release payload hash mismatch: ' + relative)
    sums = {}
    for line in (stage / 'SHA256SUMS.txt').read_text(encoding='utf-8').splitlines():
        expected, relative = line.split('  ', 1)
        if not re.fullmatch(r'[0-9a-f]{64}', expected) or relative in sums:
            raise ValueError('Invalid release checksum table')
        if sha256(checked_path(stage, relative)) != expected:
            raise ValueError('Release checksum hash mismatch: ' + relative)
        sums[relative] = expected
    if set(sums) != expected_files - {'SHA256SUMS.txt'}:
        raise ValueError('Incomplete release checksum table')
    windows = stage / 'Windows/Portable'
    win_info = checked_info(windows / 'build-info.json', 'windows-x64', commit)
    if {p.relative_to(windows).as_posix(): sha256(p) for p in windows_files(windows)} != win_info['files']:
        raise ValueError('Windows build hash mismatch')
    stem = f"{CONFIG['product']}-{CONFIG['version']}"
    installer = stage / f'Windows/Installer/{stem}-windows-x64.msi'
    with installer.open('rb') as stream:
        if stream.read(8) != bytes.fromhex('d0cf11e0a1b11ae1'):
            raise ValueError('Invalid MSI installer')
    apk = stage / f'Android/{stem}-android-arm64.apk'
    with zipfile.ZipFile(apk) as archive:
        if archive.testzip() or not {'AndroidManifest.xml', 'lib/arm64-v8a/librustdesk.so'}.issubset(archive.namelist()):
            raise ValueError('Invalid ARM64 APK')
    source = stage / f'Source/{stem}-source.zip'
    with zipfile.ZipFile(source) as archive:
        if archive.testzip() or not {'Cargo.toml', 'src/lan_only.rs', 'libs/hbb_common/src/lib.rs'}.issubset(archive.namelist()):
            raise ValueError('Incomplete corresponding source')
    bundle = artifact / f'{stem}-release.zip'
    with zipfile.ZipFile(bundle) as archive:
        entries = [entry for entry in archive.infolist() if not entry.is_dir()]
        if len(entries) != len(expected_files) or {entry.filename for entry in entries} != expected_files:
            raise ValueError('Unexpected complete release ZIP contents')
        for entry in entries:
            with archive.open(entry) as stream:
                expected = sha256(checked_path(stage, entry.filename))
                if hashlib.file_digest(stream, 'sha256').hexdigest() != expected:
                    raise ValueError('Complete release ZIP hash mismatch')
    output.mkdir(parents=True)
    for file in (installer, apk, source, bundle, stage / 'INSTALLATION.md', stage / 'release-manifest.json', stage / 'Windows/LICENCE'):
        shutil.copy2(file, output / file.name)
    (output / 'build-provenance.json').write_text(json.dumps({
        **provenance, 'source_commit': commit, 'android_certificate_sha256': CERTIFICATE,
        'verification': 'Existing CI-verified bundle; all payload and bundle file hashes rechecked.',
    }, indent=2) + '\n', encoding='utf-8')
    (output / 'SHA256SUMS.txt').write_text(''.join(
        f'{sha256(file)}  {file.name}\n' for file in sorted(output.iterdir()) if file.is_file()), encoding='utf-8')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--artifact', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--commit', required=True)
    parser.add_argument('--provenance', type=Path, required=True)
    args = parser.parse_args()
    prepare(args.artifact, args.output, args.commit, json.loads(args.provenance.read_text(encoding='utf-8')))
    print('Verified existing Windows / Android release assets; no applications were rebuilt.')


if __name__ == '__main__':
    main()
