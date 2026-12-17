class FarmerProfileModel {
  const FarmerProfileModel({
    required this.id,
    required this.fullName,
    required this.state,
    required this.district,
    required this.preferredLanguage,
    required this.farmerCategory,
    required this.cultivationStatus,
    this.mandalTaluk,
    this.village,
  });

  final String id;
  final String fullName;
  final String state;
  final String district;
  final String preferredLanguage;
  final String farmerCategory;
  final String cultivationStatus;
  final String? mandalTaluk;
  final String? village;
}

class MandiPriceRecord {
  const MandiPriceRecord({
    required this.commodity,
    required this.market,
    required this.date,
    required this.minPricePerQuintal,
    required this.maxPricePerQuintal,
    required this.modalPricePerQuintal,
    required this.source,
    required this.isOfflineCached,
    required this.isSampleData,
  });

  final String commodity;
  final String market;
  final String date;
  final double minPricePerQuintal;
  final double maxPricePerQuintal;
  final double modalPricePerQuintal;
  final String source;
  final bool isOfflineCached;
  final bool isSampleData;

  double get modalPerKg => modalPricePerQuintal / 100.0;
}
