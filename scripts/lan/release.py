"""Stamp verified build outputs and assemble Windows / Android release folders."""

import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import re
import shutil
import struct
import subprocess
import sys
import tempfile
import zipfile

ROOT = Path(__file__).resolve().parents[2]
CONFIG = json.loads((ROOT / 'packaging/lan/release.json').read_text(encoding='utf-8'))


def check_config(_args):
    cargo = (ROOT / 'Cargo.toml').read_text(encoding='utf-8')
    flutter = (ROOT / 'flutter/pubspec.yaml').read_text(encoding='utf-8')
    cargo_version = re.search(r'^version\s*=\s*"([^"]+)"', cargo, re.MULTILINE)
    flutter_version = re.search(r'^version:\s*(\S+)', flutter, re.MULTILINE)
    expected = f"{CONFIG['version']}+{CONFIG['android_version_code']}"
    if not cargo_version or cargo_version.group(1) != CONFIG['version']:
        raise ValueError('Cargo and release versions differ')
    if not flutter_version or flutter_version.group(1) != expected:
        raise ValueError('Flutter and release versions differ')
    print('Release version configuration is consistent.')


def sha256(path):
    digest = hashlib.sha256()
    with path.open('rb') as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b''):
            digest.update(block)
    return digest.hexdigest()


def write_json(path, value):
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')


def validate_commit(commit):
    if not re.fullmatch(r'[0-9a-f]{40}', commit):
        raise ValueError('A complete source commit SHA is required')


def windows_files(directory):
    executable = directory / 'rustdesk.exe'
    with executable.open('rb') as stream:
        header = stream.read(64)
        if len(header) != 64 or header[:2] != b'MZ':
            raise ValueError('Windows executable is missing or invalid')
        stream.seek(struct.unpack_from('<I', header, 60)[0])
        if stream.read(6) != b'PE\0\0\x64\x86':
            raise ValueError('A Windows x64 executable is required')
    for required in ('flutter_windows.dll', 'librustdesk.dll', 'data/flutter_assets'):
        if not (directory / required).exists():
            raise ValueError('The complete Windows app directory is required: ' + required)
    files = sorted(path for path in directory.rglob('*')
                   if path.is_file() and path.name != 'build-info.json')
    for path in directory.rglob('*'):
        if path.is_symlink():
            raise ValueError('Build output must not contain symbolic links')
        if path.suffix.lower() in ('.jks', '.keystore', '.p12', '.pfx', '.key') or path.name in ('key.properties', 'github-secrets.json'):
            raise ValueError('Build output must not contain signing credentials')
    return files


def build_info(platform, commit, mode):
    validate_commit(commit)
    return {'product': CONFIG['product'], 'version': CONFIG['version'],
            'platform': platform, 'source_commit': commit, 'build_mode': mode,
            'created_utc': datetime.now(timezone.utc).isoformat()}


def stamp_windows(args):
    directory = args.directory.resolve()
    files = windows_files(directory)
    result = subprocess.run([str(directory / 'rustdesk.exe'), '--version'],
                            check=True, capture_output=True, text=True)
    if result.stdout.strip() != CONFIG['version']:
        raise ValueError('Windows app version does not match the release configuration')
    info = build_info('windows-x64', args.commit, args.mode)
    info['files'] = {path.relative_to(directory).as_posix(): sha256(path) for path in files}
    write_json(directory / 'build-info.json', info)


def stamp_android(args):
    apk = args.apk.resolve()
    with zipfile.ZipFile(apk) as archive:
        for required in ('AndroidManifest.xml', 'lib/arm64-v8a/librustdesk.so'):
            if required not in archive.namelist():
                raise ValueError('A complete ARM64 Android app is required: ' + required)
        if archive.testzip():
            raise ValueError('APK integrity check failed')
    tools = args.build_tools.resolve()
    signer = subprocess.run([str(tools / 'apksigner'), 'verify', '--print-certs', str(apk)],
                            check=True, capture_output=True, text=True).stdout
    badging = subprocess.run([str(tools / 'aapt'), 'dump', 'badging', str(apk)],
                             check=True, capture_output=True, text=True).stdout
    debuggable = 'application-debuggable' in badging
    if f"name='{CONFIG['android_application_id']}'" not in badging:
        raise ValueError('Unexpected Android application ID')
    if f"versionName='{CONFIG['version']}'" not in badging:
        raise ValueError('Android app version does not match the release configuration')
    # Flutter --split-per-abi adds 2 * 1000 to the base version code for ARM64.
    apk_version_code = 2000 + CONFIG['android_version_code']
    if f"versionCode='{apk_version_code}'" not in badging:
        raise ValueError('Android version code does not match the release configuration')
    certificates = {value.lower() for value in re.findall(
        r'^[^\r\n]*Signer[^\r\n]* certificate SHA-256 digest: ([0-9a-fA-F]{64})\s*$', signer, re.MULTILINE)}
    if len(certificates) != 1:
        raise ValueError('Could not verify the Android signing certificate')
    if args.mode == 'release' and (debuggable or 'android debug' in signer.lower()):
        raise ValueError('Debuggable or debug-signed APKs cannot enter a release package')
    info = build_info('android-arm64', args.commit, args.mode)
    info.update(sha256=sha256(apk), debuggable=debuggable,
                certificate_sha256=next(iter(certificates)))
    write_json(apk.with_suffix('.build.json'), info)


def checked_info(path, platform, commit):
    info = json.loads(path.read_text(encoding='utf-8'))
    expected = {'product': CONFIG['product'], 'version': CONFIG['version'],
                'platform': platform, 'source_commit': commit, 'build_mode': 'release'}
    if any(info.get(key) != value for key, value in expected.items()):
        raise ValueError('Build metadata does not describe this release: ' + path.name)
    return info


def assemble(args):
    validate_commit(args.commit)
    windows, apk = args.windows.resolve(), args.android.resolve()
    win_info = checked_info(windows / 'build-info.json', 'windows-x64', args.commit)
    apk_info = checked_info(apk.with_suffix('.build.json'), 'android-arm64', args.commit)
    actual_files = {p.relative_to(windows).as_posix(): sha256(p) for p in windows_files(windows)}
    if actual_files != win_info['files']:
        raise ValueError('Windows payload changed after build verification')
    if apk_info.get('debuggable') is not False or apk_info.get('sha256') != sha256(apk):
        raise ValueError('Android payload changed or is debuggable')
    if not re.fullmatch(r'[0-9a-f]{64}', apk_info.get('certificate_sha256', '')):
        raise ValueError('A verified Android release certificate is required')
    installer = args.installer.resolve()
    with installer.open('rb') as stream:
        if stream.read(8) != bytes.fromhex('d0cf11e0a1b11ae1'):
            raise ValueError('A Windows MSI installer is required')
    with zipfile.ZipFile(args.source) as source:
        if not {'Cargo.toml', 'src/lan_only.rs', 'libs/hbb_common/src/lib.rs'}.issubset(source.namelist()):
            raise ValueError('Complete corresponding source is required')
        if source.testzip():
            raise ValueError('Source archive integrity check failed')
    output = args.output.resolve()
    output.mkdir(parents=True, exist_ok=True)
    stem = f"{CONFIG['product']}-{CONFIG['version']}"
    destination, bundle = output / CONFIG['version'], output / f'{stem}-release.zip'
    if destination.exists() or bundle.exists():
        raise ValueError('Release output already exists; use a fresh output directory')
    with tempfile.TemporaryDirectory(prefix='.release-staging-', dir=output) as temporary:
        stage = Path(temporary) / CONFIG['version']
        portable = stage / 'Windows/Portable'
        shutil.copytree(windows, portable)
        setup = stage / 'Windows/Installer'
        setup.mkdir()
        shutil.copy2(installer, setup / f'{stem}-windows-x64.msi')
        android = stage / 'Android'
        android.mkdir()
        shutil.copy2(apk, android / f'{stem}-android-arm64.apk')
        source = stage / 'Source'
        source.mkdir()
        shutil.copy2(args.source, source / f'{stem}-source.zip')
        for platform in ('Windows', 'Android'):
            shutil.copy2(ROOT / f'packaging/lan/{platform}/使用说明.txt', stage / platform)
            shutil.copy2(ROOT / 'LICENCE', stage / platform / 'LICENCE')
        shutil.copy2(ROOT / 'docs/lan/使用指南.zh-CN.md', stage / '使用指南.md')
        shutil.copy2(ROOT / 'docs/lan/INSTALLATION.en.md', stage / 'INSTALLATION.md')
        manifest = build_info('windows-and-android', args.commit, 'release')
        manifest.update(android_certificate_sha256=apk_info['certificate_sha256'],
                        windows_authenticode='not-configured', device_acceptance='pending',
                        files={p.relative_to(stage).as_posix(): sha256(p)
                               for p in sorted(stage.rglob('*')) if p.is_file()})
        write_json(stage / 'release-manifest.json', manifest)
        (stage / 'SHA256SUMS.txt').write_text(''.join(
            f'{sha256(p)}  {p.relative_to(stage).as_posix()}\n'
            for p in sorted(stage.rglob('*')) if p.is_file()), encoding='utf-8')
        staged_bundle = shutil.make_archive(str(Path(temporary) / stem), 'zip', stage)
        shutil.move(staged_bundle, bundle)
        stage.rename(destination)
    print('Release folders:', destination)
    print('Release bundle:', bundle)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest='command', required=True)
    commands.add_parser('check-config').set_defaults(run=check_config)
    for name, function in (('stamp-windows', stamp_windows), ('stamp-android', stamp_android)):
        command = commands.add_parser(name)
        command.add_argument('--commit', required=True)
        command.add_argument('--mode', choices=('release', 'validation'), required=True)
        if name == 'stamp-windows':
            command.add_argument('--directory', type=Path, required=True)
        else:
            command.add_argument('--apk', type=Path, required=True)
            command.add_argument('--build-tools', type=Path, required=True)
        command.set_defaults(run=function)
    command = commands.add_parser('assemble')
    for name in ('windows', 'android', 'installer', 'source', 'output'):
        command.add_argument('--' + name, type=Path, required=True)
    command.add_argument('--commit', required=True)
    command.set_defaults(run=assemble)
    args = parser.parse_args()
    args.run(args)


if __name__ == '__main__':
    try:
        main()
    except (ValueError, OSError, KeyError, zipfile.BadZipFile, subprocess.CalledProcessError) as error:
        # Child output is intentionally not printed: signing tools may include user configuration.
        print('Release packaging failed: ' + str(error), file=sys.stderr)
        sys.exit(1)
