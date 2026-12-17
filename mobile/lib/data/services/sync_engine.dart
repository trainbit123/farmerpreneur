import 'dart:convert';
import 'package:uuid/uuid.dart';

class QueuedMutation {
  QueuedMutation({
    required this.clientMutationId,
    required this.entityType,
    required this.operation,
    required this.payload,
    this.status = 'pending',
    this.retryCount = 0,
    this.conflictMessage,
  });

  final String clientMutationId;
  final String entityType;
  final String operation;
  final Map<String, dynamic> payload;
  String status;
  int retryCount;
  String? conflictMessage;

  Map<String, dynamic> toSyncJson() => {
        'client_mutation_id': clientMutationId,
        'entity_type': entityType,
        'operation': operation,
        'payload': payload,
      };
}

/// Offline-first persistent synchronization engine with deduplication, retry,
/// and strict server-verification guard for marketplace orders.
class OfflineSyncEngine {
  OfflineSyncEngine({required this.deviceId});

  final String deviceId;
  final Uuid _uuid = const Uuid();
  final List<QueuedMutation> _queue = [];

  List<QueuedMutation> get pendingMutations =>
      _queue.where((m) => m.status == 'pending').toList(growable: false);

  List<QueuedMutation> get conflictMutations =>
      _queue.where((m) => m.status == 'conflict').toList(growable: false);

  QueuedMutation enqueueMutation({
    required String entityType,
    required String operation,
    required Map<String, dynamic> payload,
    String? idempotencyKey,
  }) {
    final key = idempotencyKey ?? _uuid.v4();
    final existing = _queue.where((m) => m.clientMutationId == key).toList();
    if (existing.isNotEmpty) {
      return existing.first;
    }

    final sanitizedPayload = Map<String, dynamic>.from(payload);
    if (entityType == 'purchase_order') {
      // Never mark an offline order as confirmed or paid before server verification.
      sanitizedPayload['order_status'] = 'offline_draft';
      sanitizedPayload['server_verified'] = false;
    }

    final mutation = QueuedMutation(
      clientMutationId: key,
      entityType: entityType,
      operation: operation,
      payload: sanitizedPayload,
    );
    _queue.add(mutation);
    return mutation;
  }

  Future<Map<String, dynamic>> flushQueue({
    required Future<Map<String, dynamic>> Function(String payloadJson) sendBatch,
  }) async {
    final pending = pendingMutations;
    if (pending.isEmpty) {
      return {'processed_count': 0, 'results': []};
    }

    final body = jsonEncode({
      'device_id': deviceId,
      'changes': pending.map((m) => m.toSyncJson()).toList(),
    });

    try {
      final response = await sendBatch(body);
      final results = (response['results'] as List<dynamic>? ?? []);
      for (final r in results) {
        final map = r as Map<String, dynamic>;
        final id = map['client_mutation_id'] as String?;
        final status = map['status'] as String?;
        final match = _queue.where((m) => m.clientMutationId == id).firstOrNull;
        if (match == null) continue;
        if (status == 'applied' || status == 'duplicate_skipped') {
          match.status = 'synced';
        } else if (status == 'conflict' || status == 'rejected') {
          match.status = 'conflict';
          match.conflictMessage = map['conflict_details'] as String?;
        }
      }
      return response;
    } catch (_) {
      for (final m in pending) {
        m.retryCount += 1;
      }
      rethrow;
    }
  }
}
