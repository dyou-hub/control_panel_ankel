import 'dart:async';

import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:flutter_hbb/common.dart';
import 'package:flutter_hbb/common/lan_pairing_policy.dart';
import 'package:flutter_hbb/models/platform_model.dart';

Future<String?> prepareLanPeer(BuildContext context, String peer,
    {bool edit = false}) async {
  final address = bind.mainGetOptionSync(key: 'lan-resolve-peer/$peer');
  final savedKey = address.isEmpty
      ? ''
      : bind.mainGetPeerOptionSync(id: address, key: 'lan-peer-key');
  if (!edit && address.isNotEmpty && savedKey.isNotEmpty) return address;
  return showDialog<String>(
    context: context,
    builder: (_) => _LanPairDialog(address: address.isEmpty ? peer : address),
  );
}

class _LanPairDialog extends StatefulWidget {
  final String address;
  const _LanPairDialog({required this.address});

  @override
  State<_LanPairDialog> createState() => _LanPairDialogState();
}

class _LanPairDialogState extends State<_LanPairDialog> {
  final _form = GlobalKey<FormState>();
  late final TextEditingController _address;
  late final TextEditingController _key;
  late final TextEditingController _alias;
  String _profile = 'text';

  @override
  void initState() {
    super.initState();
    _address = TextEditingController(text: widget.address);
    _key = TextEditingController(
        text: bind.mainGetPeerOptionSync(
            id: widget.address, key: 'lan-peer-key'));
    _alias = TextEditingController(
        text: bind.mainGetPeerOptionSync(id: widget.address, key: 'alias'));
    final profile =
        bind.mainGetPeerOptionSync(id: widget.address, key: 'lan-profile');
    if (lanProfiles.containsKey(profile)) _profile = profile;
  }

  @override
  void dispose() {
    _address.dispose();
    _key.dispose();
    _alias.dispose();
    super.dispose();
  }

  void _save() {
    if (!_form.currentState!.validate()) return;
    final address =
        bind.mainGetOptionSync(key: 'lan-resolve-peer/${_address.text.trim()}');
    bind.mainSetPeerOptionSync(
        id: address,
        key: 'lan-peer-key',
        value: normalizeLanPairingKey(_key.text));
    bind.mainSetPeerOptionSync(
        id: address, key: 'alias', value: _alias.text.trim());
    bind.mainSetPeerOptionSync(
        id: address, key: 'lan-profile', value: _profile);
    Navigator.of(context).pop(address);
  }

  @override
  Widget build(BuildContext context) {
    return AlertDialog(
      title: const Text('配对局域网设备'),
      content: SizedBox(
        width: 440,
        child: SingleChildScrollView(
          child: Form(
            key: _form,
            child: Column(mainAxisSize: MainAxisSize.min, children: [
              const Text('在被控设备上复制并核对配对公钥。连接时仍需通过对方的访问密码或现场授权。'),
              const SizedBox(height: 16),
              TextFormField(
                controller: _address,
                decoration: const InputDecoration(
                    labelText: '被控设备局域网地址', hintText: '192.168.1.20:21118'),
                validator: (value) => bind
                        .mainGetOptionSync(
                            key: 'lan-resolve-peer/${value?.trim() ?? ''}')
                        .isEmpty
                    ? '请输入可用的局域网 IP 地址和端口'
                    : null,
              ),
              const SizedBox(height: 12),
              TextFormField(
                controller: _key,
                minLines: 2,
                maxLines: 3,
                decoration: const InputDecoration(labelText: '被控设备的配对公钥'),
                validator: (value) {
                  try {
                    normalizeLanPairingKey(value ?? '');
                    return null;
                  } on FormatException {
                    return '请粘贴完整的配对公钥（32 字节 Base64）';
                  }
                },
              ),
              TextFormField(
                controller: _alias,
                maxLength: 64,
                decoration: const InputDecoration(labelText: '设备备注（可选）'),
              ),
              DropdownButtonFormField<String>(
                value: _profile,
                decoration: const InputDecoration(labelText: '画质模式（目标 60 FPS）'),
                items: lanProfiles.entries
                    .map((entry) => DropdownMenuItem(
                        value: entry.key, child: Text(entry.value)))
                    .toList(),
                onChanged: (value) {
                  if (value != null) setState(() => _profile = value);
                },
              ),
              const SizedBox(height: 12),
              const Text('文字模式保留清晰细节；视频与游戏模式侧重流畅度。实际帧率取决于设备、编码器和 Wi-Fi。'),
            ]),
          ),
        ),
      ),
      actions: [
        if (widget.address.isNotEmpty)
          TextButton(
              onPressed: () {
                bind.mainSetPeerOptionSync(
                    id: widget.address, key: 'lan-peer-key', value: '');
                Navigator.of(context).pop();
              },
              child: const Text('清除本机配对记录')),
        TextButton(
            onPressed: () => Navigator.of(context).pop(),
            child: const Text('取消')),
        FilledButton(onPressed: _save, child: const Text('保存并连接')),
      ],
    );
  }
}

class LanPairingCard extends StatefulWidget {
  const LanPairingCard({super.key});

  @override
  State<LanPairingCard> createState() => _LanPairingCardState();
}

class _LanPairingCardState extends State<LanPairingCard> {
  Timer? _refresh;
  String _key = '';
  String _address = '';

  @override
  void initState() {
    super.initState();
    _reload();
    _refresh = Timer.periodic(const Duration(seconds: 2), (_) => _reload());
  }

  void _reload() {
    final key = bind.mainGetOptionSync(key: 'lan-identity-key');
    final ip = bind.mainGetOptionSync(key: 'local-ip-addr');
    final port = bind.mainGetOptionSync(key: 'direct-access-port');
    final address = ip.isEmpty ? '' : '$ip:${port.isEmpty ? '21118' : port}';
    if (mounted && (key != _key || address != _address)) {
      setState(() {
        _key = key;
        _address = address;
      });
    }
  }

  @override
  void dispose() {
    _refresh?.cancel();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    return Card(
      margin: const EdgeInsets.symmetric(vertical: 12),
      child: Padding(
        padding: const EdgeInsets.all(16),
        child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
          const Row(children: [
            Icon(Icons.lan_outlined),
            SizedBox(width: 8),
            Expanded(child: Text('局域网直连', style: TextStyle(fontSize: 18))),
          ]),
          const SizedBox(height: 8),
          const Text('离线使用 · 无固定服务器 · 配对后加密传输'),
          if (_address.isNotEmpty) ...[
            const SizedBox(height: 12),
            SelectableText('本机地址：$_address'),
          ],
          const SizedBox(height: 12),
          const Text('本机配对公钥'),
          SelectableText(_key.isEmpty ? '等待本机服务启动…' : _key,
              style: const TextStyle(fontFamily: 'monospace', fontSize: 12)),
          TextButton.icon(
            onPressed: _key.isEmpty
                ? null
                : () async {
                    await Clipboard.setData(ClipboardData(text: _key));
                    if (mounted) {
                      ScaffoldMessenger.of(context).showSnackBar(
                          const SnackBar(content: Text('配对公钥已复制')));
                    }
                  },
            icon: const Icon(Icons.copy, size: 16),
            label: const Text('复制公钥'),
          ),
          FilledButton.icon(
            onPressed: () async {
              final address = await prepareLanPeer(context, '', edit: true);
              if (address != null && mounted) await connect(context, address);
            },
            icon: const Icon(Icons.add_link),
            label: const Text('配对并连接设备'),
          ),
          const SizedBox(height: 8),
          DropdownButtonFormField<String>(
            value: lanReleaseKey,
            decoration: const InputDecoration(labelText: '释放鼠标与键盘'),
            items: const [
              DropdownMenuItem(value: 'right_ctrl', child: Text('右 Ctrl')),
              DropdownMenuItem(value: 'f12', child: Text('F12')),
            ],
            onChanged: (value) async {
              if (value == null) return;
              await bind.mainSetLocalOption(
                  key: 'lan-release-key', value: value);
              if (mounted) setState(() {});
            },
          ),
          const SizedBox(height: 8),
          const Text('电脑无人值守请安装后台服务并设置访问密码。安卓需先启用共享屏幕并完成系统授权。',
              style: TextStyle(fontSize: 12)),
        ]),
      ),
    );
  }
}
