class StandingCropListingModel {
  const StandingCropListingModel({
    required this.id,
    required this.cropName,
    required this.cropVariety,
    required this.location,
    required this.cultivatedAcreage,
    required this.expectedHarvestDate,
    required this.estimatedYieldTonnes,
    required this.expectedPricePerTonne,
    required this.status,
    this.yieldIsEstimateOnly = true,
  });

  final String id;
  final String cropName;
  final String cropVariety;
  final String location;
  final double cultivatedAcreage;
  final String expectedHarvestDate;
  final double estimatedYieldTonnes;
  final double expectedPricePerTonne;
  final String status;
  final bool yieldIsEstimateOnly;
}

class ProcurementBidComparison {
  const ProcurementBidComparison({
    required this.bidId,
    required this.buyerName,
    required this.buyerType,
    required this.buyerVerificationStatus,
    required this.offeredPricePerTonne,
    required this.estimatedYieldTonnes,
    required this.harvestingResponsibility,
    required this.harvestingCostFarmer,
    required this.transportationResponsibility,
    required this.transportationCostFarmer,
    required this.estimatedQualityDeductionPct,
    required this.weighingConditions,
    required this.paymentTerms,
    required this.paymentTimelineDays,
    required this.cancellationConditions,
    required this.contractRisks,
  });

  final String bidId;
  final String buyerName;
  final String buyerType;
  final String buyerVerificationStatus;
  final double offeredPricePerTonne;
  final double estimatedYieldTonnes;
  final String harvestingResponsibility;
  final double harvestingCostFarmer;
  final String transportationResponsibility;
  final double transportationCostFarmer;
  final double estimatedQualityDeductionPct;
  final String weighingConditions;
  final String paymentTerms;
  final int paymentTimelineDays;
  final String cancellationConditions;
  final List<String> contractRisks;

  double get estimatedGrossRevenue => offeredPricePerTonne * estimatedYieldTonnes;

  double get estimatedQualityDeductionInr =>
      estimatedGrossRevenue * (estimatedQualityDeductionPct / 100.0);

  /// True net realization expected by farmer after deducting farmer-borne harvesting,
  /// transport, and quality/trash deductions.
  double get estimatedNetFarmerRealization =>
      estimatedGrossRevenue -
      estimatedQualityDeductionInr -
      harvestingCostFarmer -
      transportationCostFarmer;

  double get effectiveNetPerTonne =>
      estimatedYieldTonnes > 0 ? estimatedNetFarmerRealization / estimatedYieldTonnes : 0;

  static List<ProcurementBidComparison> rankByNetRealization(
    List<ProcurementBidComparison> bids,
  ) {
    final copy = List<ProcurementBidComparison>.from(bids);
    copy.sort(
      (a, b) => b.estimatedNetFarmerRealization.compareTo(a.estimatedNetFarmerRealization),
    );
    return copy;
  }
}
