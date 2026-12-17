class FarmerCommunityModel {
  const FarmerCommunityModel({
    required this.id,
    required this.name,
    required this.entityType,
    required this.isLegallyRegisteredFpo,
    required this.location,
    required this.primaryCrops,
    required this.memberCount,
    this.registrationNumber,
  });

  final String id;
  final String name;
  final String entityType; // informal_group | registered_fpo | producer_company
  final bool isLegallyRegisteredFpo;
  final String? registrationNumber;
  final String location;
  final List<String> primaryCrops;
  final int memberCount;

  String get legalBadgeText => isLegallyRegisteredFpo
      ? 'Registered FPO (${registrationNumber ?? "Verified"})'
      : 'Informal Farmer Group (Not a registered FPO)';
}

class PooledMemberContribution {
  const PooledMemberContribution({
    required this.farmerId,
    required this.farmerName,
    required this.quantityKg,
  });

  final String farmerId;
  final String farmerName;
  final double quantityKg;
}

class PooledLotDistribution {
  const PooledLotDistribution({
    required this.totalQuantityKg,
    required this.grossRevenueInr,
    required this.totalExpensesInr,
    required this.netDistributableInr,
    required this.memberShares,
  });

  final double totalQuantityKg;
  final double grossRevenueInr;
  final double totalExpensesInr;
  final double netDistributableInr;
  final List<Map<String, dynamic>> memberShares;

  static PooledLotDistribution calculate({
    required List<PooledMemberContribution> contributions,
    required double pricePerKg,
    required double sharedTransportCost,
    required double logisticsExpenses,
  }) {
    final totalKg = contributions.fold<double>(0, (s, c) => s + c.quantityKg);
    final gross = totalKg * pricePerKg;
    final expenses = sharedTransportCost + logisticsExpenses;
    final net = gross - expenses;

    final shares = contributions.map((c) {
      final ratio = totalKg > 0 ? c.quantityKg / totalKg : 0.0;
      return {
        'farmerId': c.farmerId,
        'farmerName': c.farmerName,
        'quantityKg': c.quantityKg,
        'sharePct': double.parse((ratio * 100).toStringAsFixed(2)),
        'netPayoutInr': double.parse((net * ratio).toStringAsFixed(2)),
      };
    }).toList();

    return PooledLotDistribution(
      totalQuantityKg: totalKg,
      grossRevenueInr: gross,
      totalExpensesInr: expenses,
      netDistributableInr: net,
      memberShares: shares,
    );
  }
}
