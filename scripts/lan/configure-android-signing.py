"""Create runner-local signing properties from GitHub repository secrets."""

import base64
import argparse
import os
from pathlib import Path
import sys


def property_value(value):
    return (value.replace('\\', '\\\\').replace('\n', '\\n')
            .replace('\r', '\\r').replace('\t', '\\t'))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check-only', action='store_true')
    parser.add_argument('--cleanup', action='store_true')
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[2]
    if args.cleanup:
        temporary = Path(os.environ['RUNNER_TEMP']) / 'lan-android-signing'
        keystore = temporary / 'release.jks'
        if keystore.exists():
            (root / 'flutter/android/key.properties').unlink(missing_ok=True)
            keystore.unlink()
        if temporary.exists():
            temporary.rmdir()
        print('Removed runner-local release signing files.')
        return
    names = ('ANDROID_RELEASE_KEYSTORE_BASE64', 'ANDROID_RELEASE_STORE_PASSWORD',
             'ANDROID_RELEASE_KEY_PASSWORD', 'ANDROID_RELEASE_KEY_ALIAS')
    missing = [name for name in names if not os.environ.get(name)]
    if missing:
        raise ValueError('Missing release signing secrets: ' + ', '.join(missing))
    data = base64.b64decode(os.environ[names[0]], validate=True)
    if len(data) < 128:
        raise ValueError('Release keystore is incomplete')
    if args.check_only:
        print('Required Android release signing configuration is present.')
        return
    output = root / 'flutter/android/key.properties'
    if output.exists():
        raise ValueError('Refusing to overwrite existing signing properties')
    temporary = Path(os.environ['RUNNER_TEMP']) / 'lan-android-signing'
    temporary.mkdir(mode=0o700, parents=True, exist_ok=True)
    keystore = temporary / 'release.jks'
    keystore.write_bytes(data)
    keystore.chmod(0o600)
    properties = {
        'storeFile': keystore.as_posix(),
        'storeType': 'jks' if data.startswith(bytes.fromhex('feedfeed')) else 'pkcs12',
        'storePassword': os.environ[names[1]],
        'keyPassword': os.environ[names[2]],
        'keyAlias': os.environ[names[3]],
    }
    output.write_text(''.join(f'{k}={property_value(v)}\n' for k, v in properties.items()),
                      encoding='utf-8')
    output.chmod(0o600)
    print('Configured the fixed Android release signing key in runner-local files.')


if __name__ == '__main__':
    try:
        main()
    except (ValueError, KeyError, OSError) as error:
        print(str(error), file=sys.stderr)
        sys.exit(1)
