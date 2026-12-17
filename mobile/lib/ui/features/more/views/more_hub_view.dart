import 'package:flutter/material.dart';
import 'package:go_router/go_router.dart';

class MoreHubView extends StatelessWidget {
  const MoreHubView({super.key});

  @override
  Widget build(BuildContext context) {
    final modules = [
      ('Seeds Dept (Static Offline)', 'Certified varieties, germination test, seed rate & treatment', Icons.eco),
      ('AI Crop Doctor & Govt Doctors', 'Send plant photo to Chatbot + State & Central Govt Agri Doctors', Icons.medical_services),
      ('Weather & Climate Advisories', 'Open-Meteo + IMD-aligned alerts in regional languages', Icons.wb_sunny),
      ('Government Schemes & KCC', 'PM-KISAN, Rythu Bharosa, PMFBY, SMAM eligibility check', Icons.account_balance),
      ('Import & Export Readiness', 'DGFT IEC, APEDA RCMC, FSSAI & Phytosanitary checklist', Icons.public),
      ('Offline Packs & Sync Queue', 'Download 22-language packs & inspect queued drafts', Icons.cloud_download),
    ];

    return Scaffold(
      appBar: AppBar(title: const Text('More Agricultural Modules')),
      body: ListView(
        padding: const EdgeInsets.all(14),
        children: [
          ...modules.map((m) => Card(
                child: ListTile(
                  leading: Icon(m.$3, color: const Color(0xFF1B5E20), size: 30),
                  title: Text(m.$1, style: const TextStyle(fontWeight: FontWeight.bold)),
                  subtitle: Text(m.$2),
                  trailing: const Icon(Icons.chevron_right),
                ),
              )),
          const SizedBox(height: 12),
          OutlinedButton.icon(
            onPressed: () => context.go('/onboarding'),
            icon: const Icon(Icons.translate),
            label: const Text('Switch Language (22 Scheduled Languages)'),
          ),
        ],
      ),
    );
  }
}
