from __future__ import annotations

import json
import os
import platform
import subprocess
import sys
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent
ART = ROOT / "artifacts"
VENV = ROOT / ".venv"
PY = VENV / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
LOG = ART / "run.log"


def run(cmd: list[str], title: str, timeout: int = 1800) -> tuple[int, str]:
    print(f"\n=== {title} ===", flush=True)
    try:
        p = subprocess.run(
            cmd, cwd=ROOT, text=True, stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT, timeout=timeout, encoding="utf-8",
            errors="replace", shell=False,
        )
        output = p.stdout or ""
        print(output, flush=True)
        with LOG.open("a", encoding="utf-8") as f:
            f.write(f"\n\n===== {title} | exit={p.returncode} =====\n{output}")
        return p.returncode, output
    except subprocess.TimeoutExpired as exc:
        out = exc.stdout or ""
        if isinstance(out, bytes):
            out = out.decode("utf-8", errors="replace")
        out += "\nTIMEOUT: превышено время ожидания.\n"
        with LOG.open("a", encoding="utf-8") as f:
            f.write(f"\n\n===== {title} | TIMEOUT =====\n{out}")
        print(out, flush=True)
        return 124, out


def main() -> int:
    ART.mkdir(exist_ok=True)
    (ART / "screenshots").mkdir(exist_ok=True)
    LOG.write_text(
        f"LR5 complete checks\nStarted: {datetime.now().isoformat()}\n",
        encoding="utf-8",
    )
    results: list[dict[str, str]] = []

    def record(name: str, status: str, details: str = "") -> None:
        results.append({"check": name, "status": status, "details": details})

    print("ПОЛНАЯ ЛОКАЛЬНАЯ ПРОВЕРКА ЛАБОРАТОРНОЙ РАБОТЫ №5")
    print("Папка проекта:", ROOT)
    record("Операционная система", "INFO", platform.platform())
    record("Python", "INFO", sys.version.replace("\n", " "))

    required = ["test_login.py", "conftest.py", "requirements.txt", "pytest.ini",
                ".gitignore", ".github/workflows/tests.yml"]
    missing = [x for x in required if not (ROOT / x).exists()]
    record("Структура проекта", "PASS" if not missing else "FAIL",
           "Все основные файлы на месте" if not missing else "Нет: " + ", ".join(missing))

    if not PY.exists():
        rc, out = run([sys.executable, "-m", "venv", str(VENV)], "Создание виртуального окружения")
        record("Создание venv", "PASS" if rc == 0 and PY.exists() else "FAIL", out[-2000:])
    else:
        record("Создание venv", "PASS", "Виртуальное окружение уже существует")

    if not PY.exists():
        record("Зависимости и UI-тесты", "BLOCKED", "Не удалось создать .venv")
        record("Демонстрация обработки ошибки pytest", "BLOCKED", "Нет рабочего Python-окружения")
    else:
        rc, out = run([str(PY), "-m", "pip", "install", "-r", "requirements.txt"],
                      "Установка зависимостей")
        record("Установка зависимостей", "PASS" if rc == 0 else "FAIL", out[-2500:])
        if rc == 0:
            rc, out = run([str(PY), "-m", "playwright", "install", "chromium"],
                          "Проверка установки Chromium", timeout=1800)
            record("Установка Chromium", "PASS" if rc == 0 else "FAIL", out[-2500:])
        else:
            record("Установка Chromium", "BLOCKED", "Не установились зависимости")

        if rc == 0:
            rc_tests, out_tests = run(
                [str(PY), "-m", "pytest", "-v", "--junitxml=artifacts/junit-results.xml"],
                "Запуск пяти UI-автотестов", timeout=1800,
            )
            record("Запуск UI-автотестов", "PASS" if rc_tests == 0 else "FAIL", out_tests[-6000:])

            # Assignment 7: temporarily create a real browser test with the
            # deliberately wrong expected URL, run it, and remove it afterwards.
            demo_file = ART / "test_expected_failure_demo.py"
            demo_file.write_text(
                "from playwright.sync_api import expect\n\n"
                "def test_wrong_expected_url_demo(page):\n"
                "    page.goto('https://www.saucedemo.com/')\n"
                "    page.locator('[data-test=\"username\"]').fill('standard_user')\n"
                "    page.locator('[data-test=\"password\"]').fill('secret_sauce')\n"
                "    page.locator('[data-test=\"login-button\"]').click()\n"
                "    expect(page).to_have_url('https://www.saucedemo.com/incorrect.html')\n",
                encoding="utf-8",
            )
            try:
                rc_demo, out_demo = run(
                    [str(PY), "-m", "pytest", "-v", str(demo_file)],
                    "Демонстрация ожидаемого падения теста (задание 7)", timeout=300,
                )
            finally:
                demo_file.unlink(missing_ok=True)
            expected = rc_demo != 0 and "incorrect.html" in out_demo and "inventory.html" in out_demo
            record("Анализ ошибочного автотеста", "PASS" if expected else "FAIL",
                   "Playwright/pytest обнаружили несовпадение URL; временный тест удалён, основной test_login.py не изменён"
                   if expected else "Не удалось подтвердить ожидаемое падение. Код завершения: " + str(rc_demo))
        else:
            record("Запуск UI-автотестов", "BLOCKED", "Chromium не установлен")
            record("Анализ ошибочного автотеста", "BLOCKED", "Chromium не установлен")

    git = None
    if os.name == "nt":
        import shutil
        git = shutil.which("git")
    else:
        import shutil
        git = shutil.which("git")
    record("Git доступен", "PASS" if git else "WARN", git or "Git не найден")
    if git and (ROOT / ".git").exists():
        rc, out = run([git, "status", "--short", "--branch"], "Состояние Git")
        record("Локальный Git-репозиторий", "PASS" if rc == 0 else "FAIL", out[-2000:])
        rc, out = run([git, "remote", "-v"], "Настроенные Git remote")
        record("Удалённый GitHub remote", "PASS" if rc == 0 and out.strip() else "WARN",
               out.strip() or "origin пока не настроен")
    else:
        record("Локальный Git-репозиторий", "WARN", "Каталог .git отсутствует; запусти START_GIT.bat")
        record("Удалённый GitHub remote", "BLOCKED", "Сначала нужно создать локальный репозиторий и добавить origin")

    workflow = ROOT / ".github" / "workflows" / "tests.yml"
    if workflow.exists():
        text = workflow.read_text(encoding="utf-8")
        required_markers = ["actions/checkout@v4", "actions/setup-python@v5",
                            "playwright install --with-deps chromium", "pytest -v",
                            "workflow_dispatch", "simulate_failure", "actions/upload-artifact@v4"]
        absent = [m for m in required_markers if m not in text]
        record("Статическая проверка GitHub Actions", "PASS" if not absent else "FAIL",
               "Основные шаги и ручной режим демонстрации ошибки присутствуют"
               if not absent else "Не найдены: " + ", ".join(absent))
    else:
        record("Статическая проверка GitHub Actions", "FAIL", "tests.yml отсутствует")

    counts = {s.lower(): sum(x["status"] == s for x in results) for s in ["PASS", "FAIL", "WARN", "BLOCKED"]}
    summary = {
        "title": "ЛР №5 — полная локальная проверка",
        "started_at": datetime.now().isoformat(),
        "machine": platform.platform(),
        "python": sys.version,
        "results": results,
        "counts": counts,
        "remote_ci_note": "Удалённый GitHub Actions нельзя подтвердить локальным скриптом. После push нужно выполнить обычный workflow и ручной запуск с simulate_failure=true.",
    }
    (ART / "summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")

    print("\nИТОГ")
    for item in results:
        print(f"[{item['status']}] {item['check']}: {item['details'][:180]}")
    print("\nPASS={} FAIL={} WARN={} BLOCKED={}".format(counts.get("PASS", counts.get("pass", 0)), counts.get("FAIL", counts.get("fail", 0)), counts.get("WARN", counts.get("warn", 0)), counts.get("BLOCKED", counts.get("blocked", 0))))
    print("Результаты:", ART)
    print("Удалённый GitHub Actions проверяется после публикации проекта.")
    input("Нажми Enter для закрытия...")
    return 1 if counts["FAIL"] else 0


if __name__ == "__main__":
    raise SystemExit(main())
