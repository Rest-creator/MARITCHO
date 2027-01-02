/// Why someone is reported; the same words as on the web.
enum ReportReason {
  didntPay('DIDNT_PAY', "They didn't pay me"),
  paidLess('PAID_LESS', 'They paid less than we agreed'),
  notThere('NOT_THERE', 'Nobody was there when I came'),
  didntCome('DIDNT_COME', "They didn't come"),
  tookMoney('TOOK_MONEY', "They took money and didn't do the work"),
  changedPrice('CHANGED_PRICE', 'They asked for more than we agreed'),
  offensive('OFFENSIVE', 'Something rude, hateful or indecent'),
  scam('SCAM', 'It looks like a scam or a fake'),
  unsafe('UNSAFE', 'I felt unsafe or was treated badly'),
  other('OTHER', 'Something else');

  const ReportReason(this.code, this.label);

  /// The word the API uses.
  final String code;
  final String label;
}
