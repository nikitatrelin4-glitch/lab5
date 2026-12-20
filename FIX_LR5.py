from pathlib import Path
import re
import shutil
import sys
from datetime import datetime

ROOT = Path(__file__).resolve().parent
TEST_FILE = ROOT / "test_login.py"
CHECK_FILE = ROOT / "run_complete_checks.py"

def backup(path: Path) -> Path:
    stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    target = path.with_name(path.name + f".backup_{stamp}")
    shutil.copy2(path, target)
    return target

def patch_test():
    if not TEST_FILE.exists():
        print(f"[FAIL] Не найден файл: {TEST_FILE.name}")
        return False

    text = TEST_FILE.read_text(encoding="utf-8-sig")
    old = """page.locator('[data-test="inventory-item-name"]')"""
    new = """page.locator('.cart_item [data-test="inventory-item-name"]')"""

    if new in text:
        print("[PASS] Селектор корзины уже исправлен.")
        return True
    if old not in text:
        print('[FAIL] Не найден ожидаемый селектор inventory-item-name. Файл не изменён.')
        return False

    backup(TEST_FILE)
    TEST_FILE.write_text(text.replace(old, new), encoding="utf-8")
    print("[PASS] Исправлен поиск названия товара: теперь только внутри .cart_item.")
    return True

def patch_checker():
    if not CHECK_FILE.exists():
        print(f"[WARN] Не найден {CHECK_FILE.name}; пропускаю исправление итоговой статистики.")
        return True

    text = CHECK_FILE.read_text(encoding="utf-8-sig")
    if 'counts.get("PASS"' in text and 'counts.get("FAIL"' in text:
        print("[PASS] Формирование итоговой статистики уже исправлено.")
        return True

    # Replace the exact faulty print statement shown in the run log.
    pattern = re.compile(
        r'(?m)^(?P<indent>\s*)print\("\\\\nPASS=\{PASS\} FAIL=\{FAIL\} WARN=\{WARN\} BLOCKED=\{BLOCKED\}"\.format\(\*\*counts\)\)\s*$'
    )
    replacement = (
        r'\g<indent>print("\\nPASS={} FAIL={} WARN={} BLOCKED={}".format('
        r'counts.get("PASS", counts.get("pass", 0)), '
        r'counts.get("FAIL", counts.get("fail", 0)), '
        r'counts.get("WARN", counts.get("warn", 0)), '
        r'counts.get("BLOCKED", counts.get("blocked", 0))))'
    )
    updated, n = pattern.subn(replacement, text, count=1)

    if n == 0:
        # A less strict fallback: replace any print line with the exact summary template.
        lines = text.splitlines()
        changed = False
        for i, line in enumerate(lines):
            if 'PASS={PASS} FAIL={FAIL} WARN={WARN} BLOCKED={BLOCKED}' in line and 'format(**counts)' in line:
                indent = line[:len(line) - len(line.lstrip())]
                lines[i] = (
                    indent + 'print("\\nPASS={} FAIL={} WARN={} BLOCKED={}".format('
                    'counts.get("PASS", counts.get("pass", 0)), '
                    'counts.get("FAIL", counts.get("fail", 0)), '
                    'counts.get("WARN", counts.get("warn", 0)), '
                    'counts.get("BLOCKED", counts.get("blocked", 0))))'
                )
                changed = True
                break
        if not changed:
            print("[WARN] Строка с ошибкой KeyError не найдена автоматически. Файл не изменён.")
            return True
        updated = "\n".join(lines) + ("\n" if text.endswith("\n") else "")

    backup(CHECK_FILE)
    CHECK_FILE.write_text(updated, encoding="utf-8")
    print("[PASS] Исправлено формирование итоговой статистики.")
    return True

def main():
    print("Исправление лабораторной работы №5")
    print(f"Папка: {ROOT}")
    ok1 = patch_test()
    ok2 = patch_checker()
    if not (ok1 and ok2):
        print("\nИсправление завершено не полностью. Проверь сообщения выше.")
        return 1
    print("\nГотово. Исходные файлы сохранены в резервных копиях.")
    print("Теперь запусти START_CHECKS.bat ещё раз.")
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
