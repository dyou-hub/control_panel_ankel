import 'dart:convert';

import 'package:flutter_hbb/common/lan_pairing_policy.dart';
import 'package:flutter_test/flutter_test.dart';

void main() {
  test('accepts a complete copied device public key', () {
    final key = base64Encode(List<int>.generate(32, (index) => index));
    expect(normalizeLanPairingKey('  $key\n'), key);
  });

  test('rejects incomplete or malformed pairing keys', () {
    for (final value in [
      '',
      'not a key',
      base64Encode([1, 2, 3])
    ]) {
      expect(() => normalizeLanPairingKey(value), throwsFormatException);
    }
  });
}
