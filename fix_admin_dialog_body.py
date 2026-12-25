import os
import re

ROOT = os.getcwd()

SK_FIXED = (
    "'admin_dialog_body': "
    "'Xiaomi / HyperOS blokuje priame vyskakovacie okno z aplikácie.\\n\\n"
    "Otvor v Nastaveniach telefónu:\\n"
    "Heslá a zabezpečenie → Súkromie → Aplikácie na správu zariadenia → "
    "DNS Locker Anti-Uninstall.',"
)

EN_FIXED = (
    "'admin_dialog_body': "
    "'Xiaomi / HyperOS blocks direct popup requests.\\n\\n"
    "Open in Phone Settings:\\n"
    "Passwords & security → Privacy → Device admin apps → "
    "DNS Locker Anti-Uninstall.',"
)


def fix_text(src: str) -> tuple[str, bool]:
    changed = False

    # 1. Opraviť slovenský viacriadkový reťazec
    new_src, n1 = re.subn(
        r"'admin_dialog_body':\s*'Xiaomi / HyperOS blokuje[\s\S]*?Anti-Uninstall\.',",
        SK_FIXED,
        src,
    )
    if n1 > 0:
        changed = True
        src = new_src

    # 2. Opraviť anglický viacriadkový reťazec
    new_src, n2 = re.subn(
        r"'admin_dialog_body':\s*'Xiaomi / HyperOS blocks[\s\S]*?Anti-Uninstall\.',",
        EN_FIXED,
        src,
    )
    if n2 > 0:
        changed = True
        src = new_src

    return src, changed


def main() -> None:
    targets = []
    for dirpath, _, filenames in os.walk(ROOT):
        if ".git" in dirpath or "build" in dirpath:
            continue
        for fn in filenames:
            if fn.endswith(".py") or fn.endswith(".dart"):
                full = os.path.join(dirpath, fn)
                if os.path.abspath(full) == os.path.abspath(__file__):
                    continue
                targets.append(full)

    fixed_count = 0
    for path in targets:
        try:
            with open(path, "r", encoding="utf-8") as f:
                content = f.read()
        except Exception:
            continue

        if "'admin_dialog_body':" not in content:
            continue

        updated, changed = fix_text(content)
        if changed and updated != content:
            with open(path, "w", encoding="utf-8") as f:
                f.write(updated)
            print(f"[FIXED] {os.path.relpath(path, ROOT)}")
            fixed_count += 1

    if fixed_count == 0:
        print("[INFO] Nenašiel sa žiadny pokazený 'admin_dialog_body' reťazec.")
    else:
        print(f"[DONE] Opravené súbory: {fixed_count}")


if __name__ == "__main__":
    main()
