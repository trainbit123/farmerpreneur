import 'package:flutter_test/flutter_test.dart';

import 'package:farpreneur/domain/models/standing_crop_models.dart';

void main() {
  test('Standing crop bids rank by net farmer realization rather than headline price', () {
    const millBid = ProcurementBidComparison(
      bidId: 'mill',
      buyerName: 'Sahyadri Mill',
      buyerType: 'sugar_mill',
      buyerVerificationStatus: 'verified',
      offeredPricePerTonne: 3450,
      estimatedYieldTonnes: 135,
      harvestingResponsibility: 'buyer',
      harvestingCostFarmer: 0,
      transportationResponsibility: 'buyer',
      transportationCostFarmer: 0,
      estimatedQualityDeductionPct: 1.5,
      weighingConditions: 'Mill gate weighbridge',
      paymentTerms: '14 days RTGS',
      paymentTimelineDays: 14,
      cancellationConditions: '15 days notice',
      contractRisks: [],
    );

    const contractorBid = ProcurementBidComparison(
      bidId: 'contractor',
      buyerName: 'Deccan Contractor',
      buyerType: 'verified_contractor',
      buyerVerificationStatus: 'pending',
      offeredPricePerTonne: 3650,
      estimatedYieldTonnes: 135,
      harvestingResponsibility: 'farmer',
      harvestingCostFarmer: 67500,
      transportationResponsibility: 'farmer',
      transportationCostFarmer: 47250,
      estimatedQualityDeductionPct: 5.0,
      weighingConditions: 'Private yard',
      paymentTerms: '30 days',
      paymentTimelineDays: 30,
      cancellationConditions: '20 days defer',
      contractRisks: ['Farmer pays harvest & transport'],
    );

    final ranked = ProcurementBidComparison.rankByNetRealization([contractorBid, millBid]);
    expect(ranked.first.bidId, 'mill');
    expect(
      ranked.first.estimatedNetFarmerRealization,
      greaterThan(ranked.last.estimatedNetFarmerRealization),
    );
  });
}
