class CommandFieldRules {
  static const String snowCommand = '-christmas';

  static bool isSnowActiveFromField(String fieldText) {
    return fieldText.trim().toLowerCase() == snowCommand;
  }

  static String? describeCommand(String fieldText) {
    final normalized = fieldText.trim().toLowerCase();
    if (normalized.isEmpty) return null;
    if (normalized == snowCommand) return 'snow';
    return 'unknown';
  }
}
