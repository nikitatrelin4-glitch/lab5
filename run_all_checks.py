from __future__ import annotations
import os, sys, json, platform, subprocess, shutil, time
from pathlib import Path
from datetime import datetime

ROOT = Path(__file__).resolve().parent
ART = ROOT / "artifacts"
LOG = ART / "run.log"
SUMMARY = ART / "summary.json"
VENV = ROOT / ".venv"
IS_WIN = os.name == "nt"
PYTHON = VENV / ("Scripts/python.exe" if IS_WIN else "bin/python")
results = []

def record(name, status, details=""):
    results.append({"check": name, "status": status, "details": str(details)})

def run(cmd, label, timeout=1800, cwd=ROOT):
    print(f"\\n=== {label} ===", flush=True)
    try:
        p = subprocess.run(
            cmd, cwd=str(cwd), text=True, stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT, timeout=timeout, shell=False
        )
        output = p.stdout or ""
        print(output, flush=True)
        with LOG.open("a", encoding="utf-8") as f:
            f.write(f"\\n\\n===== {label} | exit={p.returncode} =====\\n{output}")
        return p.returncode, output
    except subprocess.TimeoutExpired as e:
        output = (e.stdout or "") + "\\nTIMEOUT"
        with LOG.open("a", encoding="utf-8") as f:
            f.write(f"\\n\\n===== {label} | TIMEOUT =====\\n{output}")
        print(output, flush=True)
        return 124, output
    except Exception as e:
        msg = repr(e)
        with LOG.open("a", encoding="utf-8") as f:
            f.write(f"\\n\\n===== {label} | ERROR =====\\n{msg}")
        print(msg, flush=True)
        return 1, msg

def main():
    ART.mkdir(exist_ok=True)
    (ART / "screenshots").mkdir(exist_ok=True)
    LOG.write_text(
        "LR5 automated verification\\nStarted: " + datetime.now().isoformat() + "\\n",
        encoding="utf-8"
    )
    print("Проверка лабораторной работы №5")
    print("Папка проекта:", ROOT)

    record("Операционная система", "INFO", platform.platform())
    record("Python запускающего скрипта", "INFO", sys.version.replace("\\n", " "))
    git = shutil.which("git")
    record("Git доступен", "PASS" if git else "WARN",
           git or "Git не найден; проверка Git-репозитория пропущена")

    required = [
        "test_login.py", "conftest.py", "requirements.txt", "pytest.ini",
        ".gitignore", ".github/workflows/tests.yml"
    ]
    missing = [x for x in required if not (ROOT / x).exists()]
    record("Структура проекта", "PASS" if not missing else "FAIL",
           "Все основные файлы на месте" if not missing else "Нет файлов: " + ", ".join(missing))

    # Create isolated virtual environment
    if not PYTHON.exists():
        rc, out = run([sys.executable, "-m", "venv", str(VENV)], "Создание виртуального окружения")
        record("Создание venv", "PASS" if rc == 0 and PYTHON.exists() else "FAIL", out[-1500:])
    else:
        record("Создание venv", "PASS", "Виртуальное окружение уже существует")

    if not PYTHON.exists():
        record("Установка зависимостей", "BLOCKED", "Не удалось создать виртуальное окружение")
    else:
        rc, out = run([str(PYTHON), "-m", "pip", "install", "--upgrade", "pip"],
                      "Обновление pip")
        record("Обновление pip", "PASS" if rc == 0 else "FAIL", out[-1000:])
        rc, out = run([str(PYTHON), "-m", "pip", "install", "-r", "requirements.txt"],
                      "Установка Python-зависимостей")
        record("Установка зависимостей", "PASS" if rc == 0 else "FAIL", out[-1500:])

        if rc == 0:
            rc, out = run([str(PYTHON), "-m", "playwright", "install", "chromium"],
                          "Установка браузера Chromium", timeout=1800)
            record("Установка Chromium", "PASS" if rc == 0 else "FAIL", out[-1500:])
            if rc == 0:
                (ART / "junit-results.xml").parent.mkdir(exist_ok=True)
                rc, out = run(
                    [str(PYTHON), "-m", "pytest", "-v",
                     "--junitxml=artifacts/junit-results.xml"],
                    "Запуск пяти UI-автотестов", timeout=1800
                )
                record("Запуск pytest", "PASS" if rc == 0 else "FAIL",
                       out[-5000:])
            else:
                record("Запуск pytest", "BLOCKED", "Chromium не установлен")
        else:
            record("Установка Chromium", "BLOCKED", "Не установились зависимости")
            record("Запуск pytest", "BLOCKED", "Не установились зависимости")

    # Git diagnostics (read-only)
    if git:
        if (ROOT / ".git").exists():
            rc, out = run([git, "status", "--short", "--branch"], "Состояние Git")
            record("Git-репозиторий", "PASS" if rc == 0 else "FAIL", out[-2000:])
            rc, out = run([git, "remote", "-v"], "Удалённые Git-репозитории")
            record("Git remote", "INFO" if rc == 0 else "WARN",
                   out.strip() or "Удалённый репозиторий не настроен")
        else:
            record("Git-репозиторий", "WARN", "Папка .git отсутствует; git init не выполнялся")

    workflow = ROOT / ".github/workflows/tests.yml"
    if workflow.exists():
        content = workflow.read_text(encoding="utf-8")
        markers = ["actions/checkout@", "actions/setup-python@", "playwright install", "pytest"]
        absent = [m for m in markers if m not in content]
        record("Проверка workflow GitHub Actions",
               "PASS" if not absent else "FAIL",
               "Ключевые шаги присутствуют" if not absent else "Не найдены: " + ", ".join(absent))
    else:
        record("Проверка workflow GitHub Actions", "FAIL", "Файл workflow отсутствует")

    passed = sum(x["status"] == "PASS" for x in results)
    failed = sum(x["status"] == "FAIL" for x in results)
    report = {
        "title": "Лабораторная работа №5 — автоматизированная проверка",
        "student": "Трелин Никита Георгиевич",
        "group": "ИДБ-25-02",
        "started_at": datetime.now().isoformat(),
        "machine": platform.platform(),
        "python": sys.version,
        "results": results,
        "counts": {"pass": passed, "fail": failed,
                   "warn": sum(x["status"] == "WARN" for x in results),
                   "blocked": sum(x["status"] == "BLOCKED" for x in results)},
        "note": "GitHub Actions удалённо проверяется только после push в GitHub; локальный скрипт проверяет файл workflow, но не может подтвердить статус удалённого запуска."
    }
    SUMMARY.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")

    print("\\n" + "=" * 58)
    print("ИТОГ ПРОВЕРКИ")
    for x in results:
        print(f"[{x['status']}] {x['check']}: {x['details'][:220]}")
    print("\\nPASS:", report["counts"]["pass"],
          "FAIL:", report["counts"]["fail"],
          "WARN:", report["counts"]["warn"],
          "BLOCKED:", report["counts"]["blocked"])
    print("\\nФайлы результатов сохранены в:", ART)
    print("Главный файл:", SUMMARY)
    print("Подробный лог:", LOG)
    print("\\nПришли мне всю папку artifacts (лучше ZIP), и я внесу подтверждённые результаты в отчёт.")
    input("\\nНажми Enter для закрытия...")
    return 0 if failed == 0 else 1

if __name__ == "__main__":
    raise SystemExit(main())
