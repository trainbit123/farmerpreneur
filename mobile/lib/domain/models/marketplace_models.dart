class HarvestListingModel {
  const HarvestListingModel({
    required this.id,
    required this.cropName,
    required this.quantityKg,
    required this.availableQuantityKg,
    required this.qualityGrade,
    required this.askingPricePerKg,
    required this.state,
    required this.district,
    required this.harvestAvailabilityDate,
    required this.status,
    this.aiSuggestedPricePerKg,
    this.farmerExtraRealizationPerKg,
    this.consumerSavingsPerKg,
    this.isOfflineDraft = false,
  });

  final String id;
  final String cropName;
  final double quantityKg;
  final double availableQuantityKg;
  final String qualityGrade;
  final double askingPricePerKg;
  final double? aiSuggestedPricePerKg;
  final double? farmerExtraRealizationPerKg;
  final double? consumerSavingsPerKg;
  final String state;
  final String district;
  final String harvestAvailabilityDate;
  final String status;
  final bool isOfflineDraft;
}

class OfflineOrderDraft {
  const OfflineOrderDraft({
    required this.clientMutationId,
    required this.listingId,
    required this.quantityKg,
    required this.deliveryOption,
    this.serverVerified = false,
  });

  final String clientMutationId;
  final String listingId;
  final double quantityKg;
  final String deliveryOption;
  /// Offline orders MUST NEVER be marked confirmed/paid until server verification completes.
  final bool serverVerified;
}
