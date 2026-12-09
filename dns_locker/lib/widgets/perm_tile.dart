import 'package:flutter/material.dart';

class PermTile extends StatelessWidget {
  final IconData icon;
  final String title;
  final String desc;
  final bool active;
  final bool requiredPerm;
  final bool lockedGreyed;
  final String statusText;
  final VoidCallback? onTap;

  const PermTile({
    super.key,
    required this.icon,
    required this.title,
    required this.desc,
    required this.active,
    required this.requiredPerm,
    this.lockedGreyed = false,
    required this.statusText,
    required this.onTap,
  });

  @override
  Widget build(BuildContext context) {
    final cs = Theme.of(context).colorScheme;
    final bool canInteract = !lockedGreyed && onTap != null;
    final Color badgeColor = active
        ? Colors.green
        : (requiredPerm ? Colors.orange : cs.onSurfaceVariant);

    final card = Card(
      margin: const EdgeInsets.only(bottom: 8),
      elevation: 0,
      color: active
          ? Colors.green.withValues(alpha: 0.10)
          : cs.surfaceContainerHighest.withValues(alpha: 0.42),
      shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(14)),
      child: ListTile(
        enabled: canInteract,
        leading: Icon(
          active ? Icons.check_circle_rounded : icon,
          color: active ? Colors.green : cs.primary,
        ),
        title: Text(
          title,
          style: const TextStyle(fontWeight: FontWeight.bold, fontSize: 14),
        ),
        subtitle: Padding(
          padding: const EdgeInsets.only(top: 4),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Text(desc, style: const TextStyle(fontSize: 12)),
              const SizedBox(height: 6),
              Container(
                padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 2),
                decoration: BoxDecoration(
                  color: badgeColor.withValues(alpha: 0.15),
                  borderRadius: BorderRadius.circular(6),
                ),
                child: Text(
                  statusText,
                  style: TextStyle(
                    fontSize: 11,
                    fontWeight: FontWeight.w700,
                    color: badgeColor,
                  ),
                ),
              ),
            ],
          ),
        ),
        trailing: canInteract ? const Icon(Icons.chevron_right_rounded) : null,
        onTap: canInteract ? onTap : null,
      ),
    );

    return lockedGreyed ? Opacity(opacity: 0.45, child: card) : card;
  }
}
