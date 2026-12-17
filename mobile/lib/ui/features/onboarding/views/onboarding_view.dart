import 'package:flutter/material.dart';
import 'package:go_router/go_router.dart';

import 'package:farpreneur/core/localization/indian_languages.dart';
import 'package:farpreneur/core/network/api_client.dart';

class OnboardingLanguageView extends StatefulWidget {
  const OnboardingLanguageView({
    super.key,
    required this.onLanguageSelected,
    this.apiClient,
  });

  final ValueChanged<String> onLanguageSelected;
  final FarpreneurApiClient? apiClient;

  @override
  State<OnboardingLanguageView> createState() => _OnboardingLanguageViewState();
}

class _OnboardingLanguageViewState extends State<OnboardingLanguageView> {
  String _selectedCode = 'te';
  String _selectedRole = 'individual_farmer';
  final _nameCtrl = TextEditingController();
  final _aadhaarCtrl = TextEditingController();
  final _phoneCtrl = TextEditingController();
  final _emailCtrl = TextEditingController();
  final _passwordCtrl = TextEditingController(text: 'Farpreneur@123');
  String _status = '';

  Future<void> _registerAndEnter() async {
    widget.onLanguageSelected(_selectedCode);
    final client = widget.apiClient;
    if (client != null && _phoneCtrl.text.trim().isNotEmpty) {
      try {
        final res = await client.postJson('/api/v1/auth/register', {
          'full_name': _nameCtrl.text.trim(),
          'aadhaar_number': _selectedRole == 'individual_farmer' ? _aadhaarCtrl.text.trim() : null,
          'phone': _phoneCtrl.text.trim(),
          'email': _emailCtrl.text.trim(),
          'password': _passwordCtrl.text,
          'preferred_language': _selectedCode,
          'role': _selectedRole,
        });
        client.setToken(res['access_token'] as String?);
        await client.getJson('/api/v1/sync/i18n/bundle?lang=$_selectedCode');
      } catch (e) {
        if (mounted) {
          setState(() => _status = 'Note: $e');
        }
      }
    }
    if (mounted) context.go('/home');
  }

  @override
  Widget build(BuildContext context) {
    final roles = [
      ('individual_farmer', 'Farmer', Icons.agriculture),
      ('consumer', 'Consumer', Icons.shopping_cart),
      ('agricultural_expert', 'Govt Doctor', Icons.medical_services),
      ('platform_admin', 'Platform Admin', Icons.admin_panel_settings),
    ];

    return Scaffold(
      appBar: AppBar(title: const Text('FARPRENEUR • Choose Role & Language')),
      body: ListView(
        padding: const EdgeInsets.all(16),
        children: [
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
          const SizedBox(height: 12),
          const Text('Login As:', style: TextStyle(fontSize: 16, fontWeight: FontWeight.bold)),
          const SizedBox(height: 8),
          Wrap(
            spacing: 8,
            runSpacing: 8,
            children: roles.map((r) {
              final selected = _selectedRole == r.$1;
              return ChoiceChip(
                avatar: Icon(r.$3, size: 18),
                label: Text(r.$2),
                selected: selected,
                onSelected: (_) => setState(() => _selectedRole = r.$1),
              );
            }).toList(),
          ),
          const SizedBox(height: 12),
          const Text(
            'Select Regional Language (22 Languages)',
            style: TextStyle(fontSize: 15, fontWeight: FontWeight.bold),
          ),
          const SizedBox(height: 6),
          DropdownButtonFormField<String>(
            value: _selectedCode,
            decoration: const InputDecoration(border: OutlineInputBorder()),
            items: scheduledIndianLanguages
                .map((l) => DropdownMenuItem(
                      value: l.code,
                      child: Text('${l.nativeName} (${l.englishName})'),
                    ))
                .toList(),
            onChanged: (v) {
              if (v != null) {
                setState(() => _selectedCode = v);
                widget.onLanguageSelected(v);
              }
            },
          ),
          const SizedBox(height: 12),
          TextField(
            controller: _nameCtrl,
            decoration: const InputDecoration(
              border: OutlineInputBorder(),
              labelText: 'Full Name',
              prefixIcon: Icon(Icons.person),
            ),
          ),
          const SizedBox(height: 10),
          if (_selectedRole == 'individual_farmer') ...[
            TextField(
              controller: _aadhaarCtrl,
              keyboardType: TextInputType.number,
              maxLength: 12,
              decoration: const InputDecoration(
                border: OutlineInputBorder(),
                labelText: 'Aadhaar Number (12 digits)',
                prefixIcon: Icon(Icons.badge),
              ),
            ),
            const SizedBox(height: 10),
          ],
          TextField(
            controller: _phoneCtrl,
            keyboardType: TextInputType.phone,
            decoration: const InputDecoration(
              border: OutlineInputBorder(),
              labelText: 'Phone Number',
              prefixIcon: Icon(Icons.phone),
            ),
          ),
          const SizedBox(height: 10),
          TextField(
            controller: _emailCtrl,
            keyboardType: TextInputType.emailAddress,
            decoration: const InputDecoration(
              border: OutlineInputBorder(),
              labelText: 'Email Address',
              prefixIcon: Icon(Icons.email),
            ),
          ),
          const SizedBox(height: 14),
          if (_status.isNotEmpty) Text(_status, style: const TextStyle(color: Colors.red)),
          FilledButton.icon(
            onPressed: _registerAndEnter,
            icon: const Icon(Icons.login),
            label: const Text('Login / Register & Open FARPRENEUR'),
          ),
        ],
      ),
    );
  }
}
