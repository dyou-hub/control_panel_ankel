import 'dart:convert';

String normalizeLanPairingKey(String value) {
  final bytes = base64Decode(value.trim());
  if (bytes.length != 32) {
    throw const FormatException('配对公钥必须是被控设备显示的完整公钥');
  }
  return base64Encode(bytes);
}

const lanProfiles = <String, String>{
  'text': '文字清晰',
  'video': '视频流畅',
  'game': '游戏低延迟',
};
