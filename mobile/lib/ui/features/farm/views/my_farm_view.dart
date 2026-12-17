import 'package:flutter/material.dart';

class MyFarmView extends StatelessWidget {
  const MyFarmView({super.key});

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(title: const Text('My Farm & Business Ledger')),
      body: ListView(
        padding: const EdgeInsets.all(14),
        children: [
          Card(
            color: const Color(0xFFE8F5E9),
            child: Padding(
              padding: const EdgeInsets.all(16),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  const Text('Farm Business Summary (Private)', style: TextStyle(fontWeight: FontWeight.bold, fontSize: 16)),
                  const SizedBox(height: 8),
                  const Text('Total Expenses: ₹8,000  •  Confirmed Revenue: ₹16,750'),
                  const SizedBox(height: 4),
                  Text(
                    'Net Profit: ₹8,750',
                    style: TextStyle(fontSize: 20, fontWeight: FontWeight.w800, color: Colors.green.shade900),
                  ),
                ],
              ),
            ),
          ),
          const SizedBox(height: 10),
          Card(
            child: ListTile(
              leading: const Icon(Icons.landscape, size: 32, color: Color(0xFF1B5E20)),
              title: const Text('Krishna Canal Farm • 3.5 Acres'),
              subtitle: const Text('Soil: Alluvial • Irrigation: Canal, Borewell • Crop: Paddy (BPT-5204)'),
              trailing: const Chip(label: Text('Kharif')),
            ),
          ),
          const SizedBox(height: 10),
          FilledButton.icon(
            onPressed: () {},
            icon: const Icon(Icons.mic),
            label: const Text('Record Expense by Voice (Offline Ready)'),
          ),
        ],
      ),
    );
  }
}
