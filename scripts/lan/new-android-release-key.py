"""Create a fixed project-owned Android signing key; never print secret values."""

import argparse
import base64
import csv
from datetime import datetime, timedelta, timezone
import io
import json
import os
from pathlib import Path
import secrets
import subprocess
import sys


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path)
    args = parser.parse_args()
    from cryptography import x509
    from cryptography.hazmat.primitives import hashes, serialization
    from cryptography.hazmat.primitives.asymmetric import rsa
    from cryptography.hazmat.primitives.serialization import pkcs12
    from cryptography.x509.oid import NameOID

    root = Path(__file__).resolve().parents[2]
    private_root = (root / '.tools/signing').resolve()
    output = (args.output or private_root / 'android-release').resolve()
    if private_root not in output.parents:
        raise ValueError('Private signing materials must stay inside .tools/signing')
    output.mkdir(parents=True, exist_ok=False, mode=0o700)
    if os.name == 'nt':
        identity = subprocess.run(['whoami.exe', '/user', '/fo', 'csv', '/nh'],
                                  check=True, capture_output=True, text=True)
        sid = next(csv.reader(io.StringIO(identity.stdout)))[1]
        subprocess.run(['icacls.exe', str(output), '/inheritance:r', '/grant:r',
                        f'*{sid}:(OI)(CI)F'], check=True, capture_output=True, text=True)
    password = secrets.token_urlsafe(32)
    alias = 'lan-release'
    key = rsa.generate_private_key(public_exponent=65537, key_size=3072)
    subject = x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, 'LAN Remote Control Release')])
    now = datetime.now(timezone.utc)
    certificate = (x509.CertificateBuilder().subject_name(subject).issuer_name(subject)
                   .public_key(key.public_key()).serial_number(x509.random_serial_number())
                   .not_valid_before(now - timedelta(days=1))
                   .not_valid_after(now + timedelta(days=10000))
                   .sign(key, hashes.SHA256()))
    store = pkcs12.serialize_key_and_certificates(
        alias.encode('ascii'), key, certificate, None,
        serialization.BestAvailableEncryption(password.encode('ascii')))
    (output / 'android-release.p12').write_bytes(store)
    (output / 'certificate.pem').write_bytes(certificate.public_bytes(serialization.Encoding.PEM))
    values = {
        'ANDROID_RELEASE_KEYSTORE_BASE64': base64.b64encode(store).decode('ascii'),
        'ANDROID_RELEASE_STORE_PASSWORD': password,
        'ANDROID_RELEASE_KEY_PASSWORD': password,
        'ANDROID_RELEASE_KEY_ALIAS': alias,
    }
    (output / 'github-secrets.json').write_text(json.dumps(values, indent=2) + '\n', encoding='utf-8')
    (output / 'README.txt').write_text(
        '这是本项目固定安卓发布签名。请离线备份整个目录，不要上传仓库、发布包或聊天。\n'
        'github-secrets.json 的四个值分别填写到自己仓库的同名 Actions secrets。\n'
        '后续升级必须使用同一密钥。该目录权限仅授予当前用户。\n', encoding='utf-8')
    for path in output.iterdir():
        path.chmod(0o600)
    print('Created private Android release signing materials:', output)
    print('Certificate SHA-256:', certificate.fingerprint(hashes.SHA256()).hex())
    print('Back up this private folder; secret values were not printed.')


if __name__ == '__main__':
    try:
        main()
    except (ValueError, OSError, ImportError, subprocess.CalledProcessError) as error:
        print('Key creation failed: ' + str(error), file=sys.stderr)
        sys.exit(1)
