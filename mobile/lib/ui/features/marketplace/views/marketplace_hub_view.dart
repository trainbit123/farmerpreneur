import 'package:flutter/material.dart';

import 'package:farpreneur/domain/models/standing_crop_models.dart';

class MarketplaceHubView extends StatefulWidget {
  const MarketplaceHubView({super.key});

  @override
  State<MarketplaceHubView> createState() => _MarketplaceHubViewState();
}

class _MarketplaceHubViewState extends State<MarketplaceHubView> with SingleTickerProviderStateMixin {
  late final TabController _tabController;

  @override
  void initState() {
    super.initState();
    _tabController = TabController(length: 2, vsync: this);
  }

  @override
  void dispose() {
    _tabController.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(
        title: const Text('FARPRENEUR Marketplace'),
        bottom: TabBar(
          controller: _tabController,
          labelColor: Colors.white,
          unselectedLabelColor: Colors.white70,
          tabs: const [
            Tab(icon: Icon(Icons.storefront), text: 'Harvested D2C'),
            Tab(icon: Icon(Icons.handshake), text: 'Standing Crop Contracts'),
          ],
        ),
      ),
      body: TabBarView(
        controller: _tabController,
        children: const [
          _HarvestD2cTab(),
          _StandingCropContractTab(),
        ],
      ),
    );
  }
}

class _HarvestD2cTab extends StatelessWidget {
  const _HarvestD2cTab();

  @override
  Widget build(BuildContext context) {
    return ListView(
      padding: const EdgeInsets.all(14),
      children: [
        Card(
          child: Padding(
            padding: const EdgeInsets.all(14),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                const Text('Paddy (BPT-5204 Sona Masoori) • Grade A', style: TextStyle(fontWeight: FontWeight.bold, fontSize: 16)),
                const SizedBox(height: 4),
                const Text('Angalakuduru, Guntur, AP • 1,200 kg available'),
                const SizedBox(height: 8),
                const Text('D2C Price: ₹33.50/kg (AI Fair Price: ₹33.43/kg)', style: TextStyle(fontWeight: FontWeight.bold, color: Color(0xFF1B5E20))),
                const SizedBox(height: 6),
                Container(
                  padding: const EdgeInsets.all(10),
                  decoration: BoxDecoration(color: const Color(0xFFE8F5E9), borderRadius: BorderRadius.circular(10)),
                  child: const Text(
                    'Transparent Savings: Farmer earns +₹9.33/kg over traditional mandi; Consumer saves ₹15.32/kg vs retail.',
                    style: TextStyle(fontSize: 13),
                  ),
                ),
                const SizedBox(height: 10),
                Row(
                  children: [
                    Expanded(child: FilledButton(onPressed: () {}, child: const Text('List My Harvest'))),
                    const SizedBox(width: 10),
                    Expanded(child: OutlinedButton(onPressed: () {}, child: const Text('Place Order'))),
                  ],
                ),
              ],
            ),
          ),
        ),
      ],
    );
  }
}

class _StandingCropContractTab extends StatelessWidget {
  const _StandingCropContractTab();

  @override
  Widget build(BuildContext context) {
    final bids = ProcurementBidComparison.rankByNetRealization([
      const ProcurementBidComparison(
        bidId: 'bid-a',
        buyerName: 'Sahyadri Cooperative Sugar Mill',
        buyerType: 'sugar_mill',
        buyerVerificationStatus: 'verified',
        offeredPricePerTonne: 3450,
        estimatedYieldTonnes: 135,
        harvestingResponsibility: 'buyer',
        harvestingCostFarmer: 0,
        transportationResponsibility: 'buyer',
        transportationCostFarmer: 0,
        estimatedQualityDeductionPct: 1.5,
        weighingConditions: 'Digital mill-gate weighbridge + SMS slip',
        paymentTerms: 'RTGS within 14 days (FRP compliant)',
        paymentTimelineDays: 14,
        cancellationConditions: '15-day prior written notice',
        contractRisks: [],
      ),
      const ProcurementBidComparison(
        bidId: 'bid-b',
        buyerName: 'Deccan Cane Contractors',
        buyerType: 'verified_contractor',
        buyerVerificationStatus: 'pending',
        offeredPricePerTonne: 3650,
        estimatedYieldTonnes: 135,
        harvestingResponsibility: 'farmer',
        harvestingCostFarmer: 67500,
        transportationResponsibility: 'farmer',
        transportationCostFarmer: 47250,
        estimatedQualityDeductionPct: 5.0,
        weighingConditions: 'Private yard weighbridge',
        paymentTerms: '30 days post-delivery',
        paymentTimelineDays: 30,
        cancellationConditions: 'Buyer may defer cutting 20 days',
        contractRisks: [
          'Buyer NOT verified yet',
          'Farmer bears harvesting & transport costs',
          'Delayed 30-day payment timeline',
        ],
      ),
    ]);

    return ListView(
      padding: const EdgeInsets.all(14),
      children: [
        Container(
          padding: const EdgeInsets.all(12),
          decoration: BoxDecoration(
            color: const Color(0xFFFFF3CD),
            borderRadius: BorderRadius.circular(12),
            border: Border.all(color: Colors.orange.shade400),
          ),
          child: const Row(
            children: [
              Icon(Icons.warning_amber_rounded, color: Colors.deepOrange, size: 28),
              SizedBox(width: 10),
              Expanded(
                child: Text(
                  'FARMER PROTECTION: Do NOT harvest standing sugarcane without a confirmed buyer agreement. Compare NET realization, not headline price.',
                  style: TextStyle(fontWeight: FontWeight.bold, fontSize: 13),
                ),
              ),
            ],
          ),
        ),
        const SizedBox(height: 12),
        const Text('3 Acres Standing Sugarcane (Co-86032 • Est. 135 tonnes*)', style: TextStyle(fontWeight: FontWeight.bold, fontSize: 16)),
        const Text('*Estimated yield is indicative and not guaranteed.', style: TextStyle(fontSize: 12, color: Colors.black54)),
        const SizedBox(height: 10),
        ...bids.asMap().entries.map((entry) {
          final isBest = entry.key == 0;
          final b = entry.value;
          return Card(
            color: isBest ? const Color(0xFFE8F5E9) : Colors.white,
            child: Padding(
              padding: const EdgeInsets.all(14),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Row(
                    mainAxisAlignment: MainAxisAlignment.spaceBetween,
                    children: [
                      Expanded(
                        child: Text(b.buyerName, style: const TextStyle(fontWeight: FontWeight.bold, fontSize: 15)),
                      ),
                      Chip(
                        label: Text(isBest ? 'BEST NET PAYOUT' : b.buyerVerificationStatus.toUpperCase()),
                        backgroundColor: isBest ? const Color(0xFFC8E6C9) : Colors.grey.shade200,
                      ),
                    ],
                  ),
                  Text('Quoted: ₹${b.offeredPricePerTonne.toStringAsFixed(0)}/tonne • Harvest: ${b.harvestingResponsibility} • Transport: ${b.transportationResponsibility}'),
                  const SizedBox(height: 6),
                  Text(
                    'Estimated NET Realization: ₹${b.estimatedNetFarmerRealization.toStringAsFixed(0)}',
                    style: const TextStyle(fontSize: 17, fontWeight: FontWeight.w800, color: Color(0xFF1B5E20)),
                  ),
                  Text('Payment: ${b.paymentTerms} | Weighing: ${b.weighingConditions}', style: const TextStyle(fontSize: 12)),
                  if (b.contractRisks.isNotEmpty) ...[
                    const SizedBox(height: 6),
                    Text('Risks: ${b.contractRisks.join(" • ")}', style: TextStyle(fontSize: 12, color: Colors.red.shade800)),
                  ],
                ],
              ),
            ),
          );
        }),
      ],
    );
  }
}
