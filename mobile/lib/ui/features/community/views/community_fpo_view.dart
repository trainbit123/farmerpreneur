import 'package:flutter/material.dart';

import 'package:farpreneur/domain/models/community_models.dart';

class CommunityFpoView extends StatelessWidget {
  const CommunityFpoView({super.key});

  @override
  Widget build(BuildContext context) {
    final pooled = PooledLotDistribution.calculate(
      contributions: const [
        PooledMemberContribution(farmerId: 'f1', farmerName: 'Ramesh', quantityKg: 200),
        PooledMemberContribution(farmerId: 'f2', farmerName: 'Lakshmi', quantityKg: 200),
        PooledMemberContribution(farmerId: 'f3', farmerName: 'Srinivas', quantityKg: 200),
        PooledMemberContribution(farmerId: 'f4', farmerName: 'Padma', quantityKg: 200),
        PooledMemberContribution(farmerId: 'f5', farmerName: 'Venkatesh', quantityKg: 200),
      ],
      pricePerKg: 100,
      sharedTransportCost: 3000,
      logisticsExpenses: 2000,
    );

    const groups = [
      FarmerCommunityModel(
        id: 'g1',
        name: 'Angalakuduru Paddy Growers Group',
        entityType: 'informal_group',
        isLegallyRegisteredFpo: false,
        location: 'Tenali, Guntur, AP',
        primaryCrops: ['Paddy', 'Pulses'],
        memberCount: 18,
      ),
      FarmerCommunityModel(
        id: 'fpo1',
        name: 'Nizamabad Haritha Farmers Producer Company Ltd.',
        entityType: 'registered_fpo',
        isLegallyRegisteredFpo: true,
        registrationNumber: 'U01100TG2024PTC182901',
        location: 'Bodhan, Nizamabad, TS',
        primaryCrops: ['Tur Pulses', 'Turmeric', 'Maize'],
        memberCount: 340,
      ),
    ];

    return Scaffold(
      appBar: AppBar(title: const Text('Farmer Communities & FPOs')),
      body: ListView(
        padding: const EdgeInsets.all(14),
        children: [
          ...groups.map((g) => Card(
                child: ListTile(
                  leading: Icon(
                    g.isLegallyRegisteredFpo ? Icons.verified_user : Icons.groups,
                    color: g.isLegallyRegisteredFpo ? const Color(0xFF1B5E20) : Colors.orange.shade800,
                    size: 32,
                  ),
                  title: Text(g.name, style: const TextStyle(fontWeight: FontWeight.bold)),
                  subtitle: Text('${g.legalBadgeText}\n${g.location} • ${g.memberCount} members'),
                  isThreeLine: true,
                ),
              )),
          const SizedBox(height: 12),
          Card(
            color: const Color(0xFFE8F5E9),
            child: Padding(
              padding: const EdgeInsets.all(14),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  const Text('Pooled Produce Lot Calculator (5 Farmers × 2 Quintals)', style: TextStyle(fontWeight: FontWeight.bold, fontSize: 15)),
                  const SizedBox(height: 6),
                  Text('Total Pooled Lot: ${pooled.totalQuantityKg.toStringAsFixed(0)} kg (10 Quintals)'),
                  Text('Gross Revenue: ₹${pooled.grossRevenueInr.toStringAsFixed(0)} | Shared Logistics: ₹${pooled.totalExpensesInr.toStringAsFixed(0)}'),
                  Text(
                    'Net Distributable: ₹${pooled.netDistributableInr.toStringAsFixed(0)} (₹19,000 per farmer)',
                    style: const TextStyle(fontWeight: FontWeight.w800, color: Color(0xFF1B5E20)),
                  ),
                ],
              ),
            ),
          ),
        ],
      ),
    );
  }
}
