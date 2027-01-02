import 'package:flutter/material.dart';

import 'package:mobile/features/accounts/presentation/legal_pages.dart';

/// "Terms and Conditions" and "Privacy Policy", each opening its page.
class LegalLinks extends StatelessWidget {
  final Color color;

  const LegalLinks({super.key, required this.color});

  @override
  Widget build(BuildContext context) {
    return Wrap(
      alignment: WrapAlignment.center,
      children: [
        _link(context, 'Terms and Conditions', LegalPage.terms),
        _link(context, 'Privacy Policy', LegalPage.privacy),
      ],
    );
  }

  Widget _link(BuildContext context, String label, LegalPage page) {
    return TextButton(
      onPressed: () => openLegalPage(context, page),
      style: TextButton.styleFrom(foregroundColor: color),
      child: Text(
        label,
        style: const TextStyle(
          fontSize: 12,
          decoration: TextDecoration.underline,
        ),
      ),
    );
  }
}
