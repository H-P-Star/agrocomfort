# Агрокомфорт — окружение разработки

Подготовка инструментов для Android-приложения на Kotlin/Compose и
Windows-приложения на Rust. Библиотека Windows-интерфейса пока не выбрана.
Исходного кода продукта здесь пока нет. Spec Kit содержит начальные шаблоны;
спецификацию первой версии предстоит согласовать отдельно.

## Работа в терминале

```bash
cd /root/sdb/agrocomfort
source scripts/env.sh
```

Для отдельной команды можно использовать обёртку:

```bash
bash scripts/with-env.sh cargo --version
```

SDK лежат в `.tools/`, крупные кэши — в `.cache/`, Python-окружение — в `.venv/`.
Все эти каталоги исключены из Git. Системные SDK и настройки Codex других
проектов не заменяются. Этот каталог находится на отдельном диске `/root/sdb`.

## Состав

| Назначение | Инструменты |
|---|---|
| Работа агента и спецификации | Существующий Codex CLI, GitHub Spec Kit 1.5.0 с навыками для Codex |
| Android | Temurin JDK 21, Gradle 8.13, Android SDK API 36, Build Tools 35/36, ADB, Android CLI |
| Проверка Android | Android Emulator, AVD `agrocomfort-api30` на Android 11 |
| Rust | Rust/Cargo 1.100.1, rustfmt, Clippy, Linux и Windows GNU targets |
| Сборка Windows EXE | MinGW-w64, `x86_64-pc-windows-gnu` |
| Веб-инструменты | Node.js 24 LTS, TypeScript, Vite, Vitest, ESLint, Prettier |
| Проверка интерфейсов | Playwright и Chromium Headless |
| Локальная облачная часть | Firebase CLI, эмуляторы Authentication и Firestore, Emulator UI |
| Вспомогательные инструменты | Python 3.12, pytest, Ruff, SQLite CLI, CMake, Ninja, ShellCheck, Xvfb |

Точные версии, адреса и контрольные суммы SDK находятся в
[`infra/toolchains.lock.json`](infra/toolchains.lock.json), JavaScript-зависимости —
в `package-lock.json`, Python-зависимости — в `infra/requirements-dev.lock`.

## Проверки

```bash
npm run env:check
npm run env:smoke
```

Первая команда проверяет установленные инструменты. Вторая создаёт временные
проверочные программы в `.cache/smoke/`, собирает Kotlin/Compose APK и Windows
EXE, запускает программу Rust под Linux, Clippy, Chromium, сборку Vite и проверку
TypeScript, а также проверяет локальные Firebase Auth и Firestore.

Проверочные мини-программы не относятся к исходному коду «Агрокомфорт».
Результаты записываются в `.cache/reports/`, подробные логи — в `.cache/logs/`.
Первый запуск сборок требует загрузки зависимостей; последующие используют кэш.

## Локальный Firebase

```bash
npm run emulators
```

Используется демонстрационный проект `demo-agrocomfort`. Для этой команды
не нужны Firebase-аккаунт, настоящий облачный проект или платёжные данные.

| Сервис | Адрес |
|---|---|
| Emulator UI | http://127.0.0.1:14000 |
| Firestore | 127.0.0.1:18080 |
| Authentication | 127.0.0.1:19099 |
| Emulator Hub | 127.0.0.1:14400 |

Конфигурация: `infra/firebase/firebase.json`. Все сервисы слушают loopback.
Временные правила Firestore запрещают весь клиентский доступ. Правила продукта
будут разработаны вместе с приложением. При проверке окружения запись/чтение
проверяются через административный интерфейс эмулятора, клиентский запрос должен
получить отказ.

## Android-эмулятор

```bash
bash scripts/android-emulator.sh
# В другом терминале после source scripts/env.sh:
adb -s emulator-5580 wait-for-device
adb -s emulator-5580 shell getprop sys.boot_completed
adb -s emulator-5580 emu kill
```

На этом хосте нет `/dev/kvm`. Скрипт автоматически использует программный режим
и SwiftShader; загрузка и тестирование устройства будут медленными. Сборка APK
и обычные JVM-тесты аппаратного ускорения не требуют.

Windows EXE собирается под Linux, но проверять Windows-интерфейс и установщик
нужно на Windows. Зависимости конкретной библиотеки интерфейса добавим после её
выбора.

## Повторная установка

```bash
bash scripts/setup-environment.sh
```

Скрипт рассчитан на Ubuntu 24.04 x86-64. Системные пакеты устанавливаются под
root; если они уже подготовлены, доступен флаг `--skip-system-packages`.
Настройки инструментов подключаются через `scripts/env.sh`.

Spec Kit установлен локально для проекта. Его базовые навыки находятся в
`.agents/skills/`, шаблоны — в `.specify/`. Начать проработку будущей спецификации
можно с `$speckit-constitution` и `$speckit-specify` в Codex после отдельного
решения перейти от настройки окружения к планированию продукта.
