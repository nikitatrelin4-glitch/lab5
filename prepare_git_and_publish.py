from __future__ import annotations

import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def git(*args: str, check: bool = True) -> subprocess.CompletedProcess[str]:
    print("\n> git " + " ".join(args), flush=True)
    result = subprocess.run(
        ["git", *args], cwd=ROOT, text=True,
        stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
        encoding="utf-8", errors="replace",
    )
    if result.stdout:
        print(result.stdout, end="" if result.stdout.endswith("\n") else "\n")
    if check and result.returncode:
        raise RuntimeError(f"Команда git завершилась с кодом {result.returncode}")
    return result


def main() -> int:
    print("ПОДГОТОВКА GIT И ПУБЛИКАЦИЯ ЛАБОРАТОРНОЙ №5")
    print("Папка проекта:", ROOT)
    if not (ROOT / ".gitignore").exists():
        print("ОШИБКА: .gitignore не найден. Распакуй комплект целиком.")
        return 1
    if not (ROOT / ".github" / "workflows" / "tests.yml").exists():
        print("ОШИБКА: GitHub Actions workflow не найден.")
        return 1
    probe = subprocess.run(["git", "--version"], text=True, capture_output=True)
    if probe.returncode:
        print("Git не найден. Установи Git for Windows и перезапусти это окно.")
        return 1
    print(probe.stdout.strip())

    if not (ROOT / ".git").exists():
        git("init", "-b", "main")
    else:
        print("Локальный Git-репозиторий уже существует — повторная инициализация не нужна.")
        git("branch", "-M", "main", check=False)

    name = git("config", "--local", "user.name", check=False).stdout.strip()
    email = git("config", "--local", "user.email", check=False).stdout.strip()
    if not name:
        name = input("Имя автора коммитов (например, Nikita Trelin): ").strip()
        if not name:
            print("Имя не может быть пустым.")
            return 1
        git("config", "--local", "user.name", name)
    if not email:
        email = input("E-mail для коммитов (лучше тот же, что в GitHub): ").strip()
        if not email or "@" not in email:
            print("Укажи корректный e-mail.")
            return 1
        git("config", "--local", "user.email", email)

    # Add only the lab source/configuration files. Do not accidentally publish
    # reports, screenshots, local data, virtual environments, or unrelated files.
    project_files = [
        ".gitignore", "requirements.txt", "pytest.ini", "test_login.py",
        "conftest.py", "README_RU.md", "run_complete_checks.py",
        "prepare_git_and_publish.py", "START_CHECKS.bat", "START_GIT.bat",
        ".github/workflows/tests.yml",
    ]
    git("add", *project_files)
    staged = git("diff", "--cached", "--quiet", check=False)
    if staged.returncode == 1:
        git("commit", "-m", "Add automated UI tests and GitHub Actions")
    elif staged.returncode == 0:
        print("Новых изменений для коммита нет.")
    else:
        print("Не удалось проверить staged changes.")
        return 1

    remotes = git("remote", "-v").stdout
    if "origin" not in remotes:
        print("\nСначала создай на GitHub ПУСТОЙ репозиторий с Public visibility.")
        print("Не добавляй при создании README, .gitignore или License.")
        print("Затем скопируй HTTPS URL вида https://github.com/USERNAME/REPOSITORY.git")
        url = input("Вставь URL репозитория (Enter — закончить без push): ").strip()
        if not url:
            print("Локальный Git готов. Удалённый репозиторий пока не подключён.")
            return 0
        if not url.startswith("https://github.com/") or not url.endswith(".git"):
            print("Ожидается HTTPS URL GitHub, заканчивающийся на .git")
            return 1
        git("remote", "add", "origin", url)
    else:
        print("Remote origin уже настроен:")
        print(remotes)

    print("\nСейчас будет отправка коммита на GitHub. Если появится окно авторизации Git Credential Manager, войди в свой GitHub.")
    answer = input("Выполнить git push -u origin main? (да/нет): ").strip().lower()
    if answer not in {"да", "д", "yes", "y"}:
        print("Push пропущен. Для публикации позже выполни: git push -u origin main")
        return 0
    pushed = git("push", "-u", "origin", "main", check=False)
    if pushed.returncode:
        print("Push не выполнен. Проверь URL, доступ к GitHub и авторизацию.")
        print("Повторить можно командой: git push -u origin main")
        return pushed.returncode
    print("\nЛокальный репозиторий создан, коммит сохранён, push выполнен.")
    print("Теперь открой репозиторий GitHub → Actions и проверь workflow Automated UI Tests.")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except RuntimeError as exc:
        print("ОШИБКА:", exc)
        raise SystemExit(1)
