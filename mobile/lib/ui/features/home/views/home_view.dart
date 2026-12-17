import 'package:flutter/material.dart';
import 'package:go_router/go_router.dart';

import 'package:farpreneur/ui/core/widgets/offline_banner.dart';

class HomeView extends StatelessWidget {
  const HomeView({super.key});

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(
        title: const Text('FARPRENEUR'),
        actions: [
          IconButton(
            icon: const Icon(Icons.translate),
            tooltip: 'Change Language',
            onPressed: () => context.go('/onboarding'),
          ),
          IconButton(
            icon: const Icon(Icons.apps),
            tooltip: 'More Modules',
            onPressed: () => context.push('/more'),
          ),
        ],
      ),
      body: ListView(
        padding: const EdgeInsets.all(14),
        children: [
          const OfflineStatusBanner(
            isOffline: false,
            pendingSyncCount: 0,
            lastSyncedLabel: '17 Dec 2026',
          ),
          const SizedBox(height: 8),
          ClipRRect(
            borderRadius: BorderRadius.circular(14),
            child: Image.asset(
              'assets/images/crop_paddy.jpg',
              height: 140,
              width: double.infinity,
              fit: BoxFit.cover,
              errorBuilder: (_, __, ___) => const SizedBox.shrink(),
            ),
          ),
          const SizedBox(height: 10),
          Card(
            child: ListTile(
              leading: const CircleAvatar(
                backgroundColor: Color(0xFFFFF3CD),
                child: Icon(Icons.thunderstorm, color: Colors.deepOrange),
              ),
              title: const Text('Guntur Weather Advisory (Cached Ref)', style: TextStyle(fontWeight: FontWeight.bold)),
              subtitle: const Text('29.5°C • 75% Rain chance tomorrow. Postpone pesticide spraying.'),
              trailing: VoiceGuidanceButton(label: 'Weather', onPressed: () {}),
            ),
          ),
          const SizedBox(height: 10),
          Card(
            child: Padding(
              padding: const EdgeInsets.all(14),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  const Text('Latest Synchronized Mandi Prices (Sample Ref)', style: TextStyle(fontWeight: FontWeight.bold, fontSize: 16)),
                  const SizedBox(height: 8),
                  const Row(
                    mainAxisAlignment: MainAxisAlignment.spaceBetween,
                    children: [
                      Text('Paddy (Tenali e-NAM)'),
                      Text('₹2,620 / quintal', style: TextStyle(fontWeight: FontWeight.bold, color: Color(0xFF1B5E20))),
                    ],
                  ),
                  const Divider(),
                  const Row(
                    mainAxisAlignment: MainAxisAlignment.spaceBetween,
                    children: [
                      Text('Tur Pulses (Nizamabad)'),
                      Text('₹8,100 / quintal', style: TextStyle(fontWeight: FontWeight.bold, color: Color(0xFF1B5E20))),
                    ],
                  ),
                ],
              ),
            ),
          ),
          const SizedBox(height: 12),
          GridView.count(
            crossAxisCount: 2,
            shrinkWrap: true,
            physics: const NeverScrollableScrollPhysics(),
            mainAxisSpacing: 10,
            crossAxisSpacing: 10,
            childAspectRatio: 1.3,
            children: [
              _QuickActionTile(
                icon: Icons.medical_services,
                label: 'AI Crop Doctor',
                color: Colors.red.shade700,
                onTap: () => context.push('/more'),
              ),
              _QuickActionTile(
                icon: Icons.agriculture,
                label: 'Standing Crop\n(Sugarcane)',
                color: Colors.orange.shade800,
                onTap: () => context.go('/marketplace'),
              ),
              _QuickActionTile(
                icon: Icons.account_balance,
                label: 'Govt Schemes\n(PM-KISAN / PMFBY)',
                color: Colors.indigo.shade700,
                onTap: () => context.push('/more'),
              ),
              _QuickActionTile(
                icon: Icons.groups,
                label: 'FPO & Pooled\nProduce',
                color: const Color(0xFF1B5E20),
                onTap: () => context.go('/community'),
              ),
            ],
          ),
        ],
      ),
    );
  }
}

class _QuickActionTile extends StatelessWidget {
  const _QuickActionTile({
    required this.icon,
    required this.label,
    required this.color,
    required this.onTap,
  });

  final IconData icon;
  final String label;
  final Color color;
  final VoidCallback onTap;

  @override
  Widget build(BuildContext context) {
    return Card(
      child: InkWell(
        borderRadius: BorderRadius.circular(16),
        onTap: onTap,
        child: Padding(
          padding: const EdgeInsets.all(12),
          child: Column(
            mainAxisAlignment: MainAxisAlignment.center,
            children: [
              Icon(icon, size: 36, color: color),
              const SizedBox(height: 8),
              Text(
                label,
                textAlign: TextAlign.center,
                style: const TextStyle(fontWeight: FontWeight.bold, fontSize: 14),
              ),
            ],
          ),
        ),
      ),
    );
  }
}
