import 'package:flutter/material.dart';
import 'package:url_launcher/url_launcher.dart';

import 'package:mobile/core/network/api_config.dart';

/// Pages that live on the website, so the app and the web never say different
/// things.
enum LegalPage {
  terms('terms'),
  privacy('privacy');

  final String path;

  const LegalPage(this.path);

  Uri get uri => Uri.parse(ApiConfig.baseUrl).resolve('/$path');
}

Future<void> openLegalPage(BuildContext context, LegalPage page) async {
  final ScaffoldMessengerState messenger = ScaffoldMessenger.of(context);
  bool isOpen = false;
  try {
    isOpen = await launchUrl(page.uri, mode: LaunchMode.externalApplication);
  } on Exception {
    isOpen = false;
  }
  if (isOpen || !messenger.mounted) return;
  messenger.showSnackBar(
    SnackBar(content: Text('Open ${page.uri} in your browser.')),
  );
}
