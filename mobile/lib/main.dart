import 'package:flutter/material.dart';
import 'package:flutter_localizations/flutter_localizations.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import 'package:farpreneur/core/router/app_router.dart';
import 'package:farpreneur/core/theme/app_theme.dart';

void main() {
  runApp(const ProviderScope(child: FarpreneurApp()));
}

class FarpreneurApp extends StatefulWidget {
  const FarpreneurApp({super.key});

  @override
  State<FarpreneurApp> createState() => _FarpreneurAppState();
}

class _FarpreneurAppState extends State<FarpreneurApp> {
  Locale _locale = const Locale('en');
  late final _router = createFarpreneurRouter(
    onLanguageSelected: (code) {
      setState(() {
        _locale = Locale(code);
      });
    },
  );

  @override
  Widget build(BuildContext context) {
    return MaterialApp.router(
      title: 'FARPRENEUR',
      debugShowCheckedModeBanner: false,
      theme: FarpreneurTheme.lightTheme(),
      locale: _locale,
      localizationsDelegates: const [
        GlobalMaterialLocalizations.delegate,
        GlobalWidgetsLocalizations.delegate,
        GlobalCupertinoLocalizations.delegate,
      ],
      supportedLocales: const [
        Locale('en'),
        Locale('hi'),
        Locale('te'),
      ],
      routerConfig: _router,
    );
  }
}
