import 'package:flutter_test/flutter_test.dart';

import 'package:farpreneur/data/services/sync_engine.dart';

void main() {
  test('Offline order drafts never self-confirm and deduplicate by clientMutationId', () async {
    final engine = OfflineSyncEngine(deviceId: 'android-device-1');

    final m1 = engine.enqueueMutation(
      entityType: 'purchase_order',
      operation: 'create',
      idempotencyKey: 'order-draft-1',
      payload: {
        'listing_id': 'list-1',
        'quantity_kg': 25,
        'order_status': 'confirmed', // Attempted client spoof must be overridden
        'server_verified': true,
      },
    );
    final m2 = engine.enqueueMutation(
      entityType: 'purchase_order',
      operation: 'create',
      idempotencyKey: 'order-draft-1',
      payload: {'listing_id': 'list-1', 'quantity_kg': 25},
    );

    expect(identical(m1, m2), isTrue);
    expect(m1.payload['order_status'], 'offline_draft');
    expect(m1.payload['server_verified'], isFalse);

    await engine.flushQueue(sendBatch: (_) async {
      return {
        'processed_count': 1,
        'results': [
          {'client_mutation_id': 'order-draft-1', 'status': 'applied'}
        ],
      };
    });

    expect(engine.pendingMutations, isEmpty);
  });
}
