import 'package:flutter/material.dart';
import 'package:go_router/go_router.dart';

import 'package:farpreneur/ui/features/assistant/views/voice_assistant_view.dart';
import 'package:farpreneur/ui/features/community/views/community_fpo_view.dart';
import 'package:farpreneur/ui/features/farm/views/my_farm_view.dart';
import 'package:farpreneur/ui/features/home/views/home_view.dart';
import 'package:farpreneur/ui/features/marketplace/views/marketplace_hub_view.dart';
import 'package:farpreneur/ui/features/more/views/more_hub_view.dart';
import 'package:farpreneur/ui/features/onboarding/views/onboarding_view.dart';

GoRouter createFarpreneurRouter({required ValueChanged<String> onLanguageSelected}) {
  return GoRouter(
    initialLocation: '/onboarding',
    routes: [
      GoRoute(
        path: '/onboarding',
        builder: (context, state) => OnboardingLanguageView(
          onLanguageSelected: onLanguageSelected,
        ),
      ),
      GoRoute(
        path: '/more',
        builder: (context, state) => const MoreHubView(),
      ),
      StatefulShellRoute.indexedStack(
        builder: (context, state, navigationShell) {
          return ScaffoldWithNavBar(navigationShell: navigationShell);
        },
        branches: [
          StatefulShellBranch(
            routes: [GoRoute(path: '/home', builder: (_, __) => const HomeView())],
          ),
          StatefulShellBranch(
            routes: [GoRoute(path: '/my-farm', builder: (_, __) => const MyFarmView())],
          ),
          StatefulShellBranch(
            routes: [GoRoute(path: '/marketplace', builder: (_, __) => const MarketplaceHubView())],
          ),
          StatefulShellBranch(
            routes: [GoRoute(path: '/community', builder: (_, __) => const CommunityFpoView())],
          ),
          StatefulShellBranch(
            routes: [GoRoute(path: '/assistant', builder: (_, __) => const VoiceAssistantView())],
          ),
        ],
      ),
    ],
  );
}

class ScaffoldWithNavBar extends StatelessWidget {
  const ScaffoldWithNavBar({
    super.key,
    required this.navigationShell,
  });

  final StatefulNavigationShell navigationShell;

  @override
  Widget build(BuildContext context) {
    final isWide = MediaQuery.sizeOf(context).width >= 760;

    if (isWide) {
      // Tablet / Laptop left-corner portal NavigationRail
      return Scaffold(
        body: Row(
          children: [
            NavigationRail(
              selectedIndex: navigationShell.currentIndex,
              onDestinationSelected: (index) {
                navigationShell.goBranch(
                  index,
                  initialLocation: index == navigationShell.currentIndex,
                );
              },
              labelType: NavigationRailLabelType.all,
              destinations: const [
                NavigationRailDestination(icon: Icon(Icons.home), label: Text('Home')),
                NavigationRailDestination(icon: Icon(Icons.agriculture), label: Text('My Farm')),
                NavigationRailDestination(icon: Icon(Icons.storefront), label: Text('Market')),
                NavigationRailDestination(icon: Icon(Icons.groups), label: Text('Community')),
                NavigationRailDestination(icon: Icon(Icons.medical_services), label: Text('Doctor')),
              ],
            ),
            const VerticalDivider(thickness: 1, width: 1),
            Expanded(child: navigationShell),
          ],
        ),
      );
    }

    return Scaffold(
      body: navigationShell,
      bottomNavigationBar: NavigationBar(
        selectedIndex: navigationShell.currentIndex,
        onDestinationSelected: (index) {
          navigationShell.goBranch(
            index,
            initialLocation: index == navigationShell.currentIndex,
          );
        },
        destinations: const [
          NavigationDestination(icon: Icon(Icons.home), label: 'Home'),
          NavigationDestination(icon: Icon(Icons.agriculture), label: 'My Farm'),
          NavigationDestination(icon: Icon(Icons.storefront), label: 'Marketplace'),
          NavigationDestination(icon: Icon(Icons.groups), label: 'Community'),
          NavigationDestination(icon: Icon(Icons.mic), label: 'Assistant'),
        ],
      ),
    );
  }
}
