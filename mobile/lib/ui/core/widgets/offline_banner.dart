import 'package:flutter/material.dart';

class OfflineStatusBanner extends StatelessWidget {
  const OfflineStatusBanner({
    super.key,
    required this.isOffline,
    required this.pendingSyncCount,
    this.lastSyncedLabel,
    this.onManualSync,
  });

  final bool isOffline;
  final int pendingSyncCount;
  final String? lastSyncedLabel;
  final VoidCallback? onManualSync;

  @override
  Widget build(BuildContext context) {
    if (!isOffline && pendingSyncCount == 0) {
      return const SizedBox.shrink();
    }

    final bgColor = isOffline ? const Color(0xFFFFF3CD) : const Color(0xFFE3F2FD);
    final icon = isOffline ? Icons.cloud_off : Icons.sync;
    final message = isOffline
        ? 'OFFLINE MODE • Cached data (${lastSyncedLabel ?? "local pack"}). $pendingSyncCount change(s) queued.'
        : '$pendingSyncCount offline change(s) ready to sync.';

    return Semantics(
      liveRegion: true,
      child: Container(
        width: double.infinity,
        padding: const EdgeInsets.symmetric(horizontal: 14, vertical: 10),
        color: bgColor,
        child: Row(
          children: [
            Icon(icon, size: 22, color: Colors.black87),
            const SizedBox(width: 10),
            Expanded(
              child: Text(
                message,
                style: const TextStyle(fontWeight: FontWeight.w600, fontSize: 13),
              ),
            ),
            if (!isOffline && onManualSync != null)
              TextButton(
                onPressed: onManualSync,
                child: const Text('SYNC NOW'),
              ),
          ],
        ),
      ),
    );
  }
}

class VoiceGuidanceButton extends StatelessWidget {
  const VoiceGuidanceButton({
    super.key,
    required this.label,
    required this.onPressed,
  });

  final String label;
  final VoidCallback onPressed;

  @override
  Widget build(BuildContext context) {
    return IconButton.filledTonal(
      onPressed: onPressed,
      icon: const Icon(Icons.volume_up),
      tooltip: 'Listen: $label',
    );
  }
}
