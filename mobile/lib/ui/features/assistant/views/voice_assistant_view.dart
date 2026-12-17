import 'package:flutter/material.dart';

class VoiceAssistantView extends StatefulWidget {
  const VoiceAssistantView({super.key});

  @override
  State<VoiceAssistantView> createState() => _VoiceAssistantViewState();
}

class _VoiceAssistantViewState extends State<VoiceAssistantView> {
  final TextEditingController _controller = TextEditingController();
  String _reply = 'Tap the microphone or pick a common question below. Works offline with downloaded knowledge packs!';

  final List<String> _quickPrompts = const [
    'What should I cultivate in my land?',
    'What is the latest available price of paddy?',
    'What is the expected weather tomorrow?',
    'Why are my plant leaves turning yellow?',
    'How can I sell my sugarcane?',
    'What government schemes are available?',
  ];

  void _ask(String q) {
    setState(() {
      _controller.text = q;
      if (q.toLowerCase().contains('sugarcane')) {
        _reply = 'Do NOT harvest standing sugarcane without a confirmed sugar mill contract. Open Marketplace -> Standing Crop Contracts to compare net bids.';
      } else if (q.toLowerCase().contains('yellow')) {
        _reply = 'Yellowing paddy leaves may indicate Brown Plant Hopper or Nitrogen deficiency. Inspect 10 hills near water line and escalate photo to KVK Crop Doctor before spraying.';
      } else {
        _reply = 'Grounded Response Ready: Connect to backend /api/v1/intelligence/voice-assistant or use local SQLite knowledge pack offline.';
      }
    });
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(title: const Text('FARPRENEUR Voice Assistant')),
      body: Padding(
        padding: const EdgeInsets.all(16),
        child: Column(
          children: [
            Card(
              color: const Color(0xFFE8F5E9),
              child: Padding(
                padding: const EdgeInsets.all(16),
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    ClipRRect(
                      borderRadius: BorderRadius.circular(10),
                      child: Image.asset(
                        'assets/images/disease_leaf_blast.jpg',
                        height: 110,
                        width: double.infinity,
                        fit: BoxFit.cover,
                        errorBuilder: (_, __, ___) => const SizedBox.shrink(),
                      ),
                    ),
                    const SizedBox(height: 10),
                    const Row(
                      children: [
                        Icon(Icons.record_voice_over, color: Color(0xFF1B5E20)),
                        SizedBox(width: 8),
                        Expanded(
                          child: Text(
                            'AI Crop Doctor + State & Central Govt Doctors',
                            style: TextStyle(fontWeight: FontWeight.bold, fontSize: 15),
                          ),
                        ),
                      ],
                    ),
                    const SizedBox(height: 8),
                    Text(_reply, style: const TextStyle(fontSize: 14)),
                  ],
                ),
              ),
            ),
            const SizedBox(height: 12),
            Expanded(
              child: ListView(
                children: [
                  const Text('Tap a Common Question:', style: TextStyle(fontWeight: FontWeight.bold)),
                  const SizedBox(height: 8),
                  ..._quickPrompts.map((p) => Padding(
                        padding: const EdgeInsets.only(bottom: 8),
                        child: OutlinedButton.icon(
                          onPressed: () => _ask(p),
                          icon: const Icon(Icons.question_answer),
                          label: Align(alignment: Alignment.centerLeft, child: Text(p)),
                        ),
                      )),
                ],
              ),
            ),
            Row(
              children: [
                Expanded(
                  child: TextField(
                    controller: _controller,
                    decoration: const InputDecoration(
                      border: OutlineInputBorder(),
                      labelText: 'Ask in your language',
                    ),
                  ),
                ),
                const SizedBox(width: 10),
                FloatingActionButton.large(
                  onPressed: () => _ask(_controller.text.isEmpty ? _quickPrompts.first : _controller.text),
                  backgroundColor: const Color(0xFF1B5E20),
                  foregroundColor: Colors.white,
                  child: const Icon(Icons.mic, size: 34),
                ),
              ],
            ),
          ],
        ),
      ),
    );
  }
}
