import 'dart:io';
import 'package:drift/drift.dart';
import 'package:drift/native.dart';
import 'package:path/path.dart' as p;
import 'package:path_provider/path_provider.dart';

part 'app_database.g.dart';

/// Offline agricultural knowledge packs (15 categories, crop guides, pests, schemes)
class LocalKnowledgeEntries extends Table {
  TextColumn get id => text()();
  TextColumn get category => text()();
  TextColumn get title => text()();
  TextColumn get contentJson => text()();
  TextColumn get languageCode => text().withDefault(const Constant('en'))();
  TextColumn get packVersion => text().withDefault(const Constant('1.0.0'))();
  DateTimeColumn get verifiedAt => dateTime()();

  @override
  Set<Column> get primaryKey => {id};
}

/// Cached Agmarknet / e-NAM market prices with explicit source & date
class LocalMandiPrices extends Table {
  TextColumn get id => text()();
  TextColumn get commodity => text()();
  TextColumn get state => text()();
  TextColumn get district => text()();
  TextColumn get marketName => text()();
  TextColumn get priceDate => text()();
  RealColumn get minPricePerQuintal => real()();
  RealColumn get maxPricePerQuintal => real()();
  RealColumn get modalPricePerQuintal => real()();
  TextColumn get sourceName => text()();
  BoolColumn get isSampleData => boolean().withDefault(const Constant(false))();
  DateTimeColumn get syncedAt => dateTime()();

  @override
  Set<Column> get primaryKey => {id};
}

/// Cached weather forecasts with explicit offline/stale timestamp
class LocalWeatherCache extends Table {
  TextColumn get id => text()();
  TextColumn get district => text()();
  TextColumn get forecastDate => text()();
  RealColumn get tempMinC => real()();
  RealColumn get tempMaxC => real()();
  RealColumn get rainProbabilityPct => real()();
  RealColumn get windSpeedKmph => real()();
  TextColumn get advisoriesJson => text()();
  TextColumn get sourceName => text()();
  DateTimeColumn get syncedAt => dateTime()();

  @override
  Set<Column> get primaryKey => {id};
}

/// Local harvest listing drafts (with local photo paths) & offline order drafts
class LocalListingDrafts extends Table {
  TextColumn get clientMutationId => text()();
  TextColumn get cropName => text()();
  RealColumn get quantityKg => real()();
  TextColumn get qualityGrade => text()();
  RealColumn get askingPricePerKg => real()();
  TextColumn get localPhotoPathsJson => text().withDefault(const Constant('[]'))();
  BoolColumn get isPublished => boolean().withDefault(const Constant(false))();
  DateTimeColumn get createdAt => dateTime()();

  @override
  Set<Column> get primaryKey => {clientMutationId};
}

/// Offline farm expenses (including voice-entered expenses)
class LocalExpenses extends Table {
  TextColumn get clientMutationId => text()();
  TextColumn get category => text()();
  RealColumn get amountInr => real()();
  TextColumn get description => text().nullable()();
  BoolColumn get enteredViaVoice => boolean().withDefault(const Constant(false))();
  TextColumn get expenseDate => text()();
  BoolColumn get synced => boolean().withDefault(const Constant(false))();

  @override
  Set<Column> get primaryKey => {clientMutationId};
}

/// Persistent background synchronization queue with retry & conflict tracking
class OfflineSyncQueueItems extends Table {
  TextColumn get clientMutationId => text()();
  TextColumn get entityType => text()(); // expense | harvest_listing | purchase_order
  TextColumn get operation => text()(); // create | update | delete
  TextColumn get payloadJson => text()();
  TextColumn get status => text().withDefault(const Constant('pending'))(); // pending | synced | conflict
  IntColumn get retryCount => integer().withDefault(const Constant(0))();
  TextColumn get conflictMessage => text().nullable()();
  DateTimeColumn get createdAt => dateTime()();

  @override
  Set<Column> get primaryKey => {clientMutationId};
}

LazyDatabase _openConnection() {
  return LazyDatabase(() async {
    final dbFolder = await getApplicationDocumentsDirectory();
    final file = File(p.join(dbFolder.path, 'farpreneur_offline.sqlite'));
    return NativeDatabase.createInBackground(file);
  });
}

@DriftDatabase(tables: [
  LocalKnowledgeEntries,
  LocalMandiPrices,
  LocalWeatherCache,
  LocalListingDrafts,
  LocalExpenses,
  OfflineSyncQueueItems,
])
class AppDatabase extends _$AppDatabase {
  AppDatabase([QueryExecutor? executor]) : super(executor ?? _openConnection());

  @override
  int get schemaVersion => 1;
}
