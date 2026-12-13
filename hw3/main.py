# === ВАРИАНТ ===
# ДЗ3 · вариант для: SVETA12345
# Логи — в папке hw3/logs/ (их создал hw_variant.py). Файл <сервер>.log пишет сервер <сервер>.
# SERVER_TIMEZONES: сервер -> часовой пояс, где он стоит (имя для zoneinfo.ZoneInfo).
# Время в строке без пояса (без Z и без +03:00) — местное время сервера в этом поясе.
SERVER_TIMEZONES = {
    "billing": "Europe/London",
    "cache": "Europe/Rome",
    "cdn": "Europe/Helsinki",
    "gateway": "Europe/Lisbon",
    "worker": "Asia/Novosibirsk",
}
# === КОНЕЦ ВАРИАНТА ===

import json
import re
from datetime import datetime, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

LEVELS = ("DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL")
ENCODINGS = ("utf-8-sig", "utf-8", "cp1251")

BASE_DIR = Path(__file__).resolve().parent
LOGS_DIR = BASE_DIR / "logs"
REPORT_JSON = BASE_DIR / "report.json"
REPORT_TXT = BASE_DIR / "report.txt"

MSK = ZoneInfo("Europe/Moscow")
UTC = timezone.utc


def parse_line(line: str) -> tuple[datetime, str, str]:
    """Разбирает одну непустую строку лога. На кривой строке бросает ValueError."""
    parts = line.strip().split(" | ", 2)
    if len(parts) != 3:
        raise ValueError("строка не делится на три части через ' | '")
    time_text, level, message = parts
    if level not in LEVELS:
        raise ValueError(f"неизвестный уровень {level!r}")
    if not message:
        raise ValueError("пустое сообщение после второго разделителя")
    try:
        moment = datetime.fromisoformat(time_text)
    except ValueError as exc:
        raise ValueError(f"некорректное время {time_text!r}: {exc}") from exc
    return moment, level, message


def read_log(path: Path):
    """Читает файл целиком, подбирая его кодировку из трёх допустимых."""
    data = path.read_bytes()
    for encoding in ENCODINGS:
        try:
            return data.decode(encoding)
        except UnicodeDecodeError:
            continue
    raise ValueError(f"не удалось определить кодировку файла {path.name}")


def load_log(path: Path, zone_name: str) -> tuple[list[tuple[datetime, str, str]], list[dict]]:
    """Возвращает (все разобранные строки в UTC, список битых строк) для одного файла."""
    zone = ZoneInfo(zone_name)
    records: list[tuple[datetime, str, str]] = []
    bad_lines: list[dict] = []
    previous_wall: datetime | None = None
    fold = 0

    for line_no, line in enumerate(read_log(path).splitlines(), start=1):
        if not line.strip():
            continue
        try:
            moment, level, message = parse_line(line)
        except ValueError as exc:
            bad_lines.append({"file": path.name, "line_no": line_no, "reason": str(exc)})
            continue

        if moment.tzinfo is None:
            if previous_wall is not None and moment < previous_wall:
                fold = 1
            previous_wall = moment
            moment = moment.replace(tzinfo=zone, fold=fold)

        records.append((moment.astimezone(UTC), level, message))

    return records, bad_lines


def bad_line_key(item: dict) -> tuple[str, int]:
    return item["file"], item["line_no"]


def error_key(item: tuple[str, int]) -> tuple[int, str]:
    return -item[1], item[0]


def build_report() -> tuple[dict, list[tuple[datetime, str, str]]]:
    """Собирает отчёт по всем *.log из папки hw3/logs/."""
    records: list[tuple[datetime, str, str]] = []
    bad_lines: list[dict] = []

    for path in sorted(LOGS_DIR.glob("*.log")):
        server = path.stem
        if server not in SERVER_TIMEZONES:
            raise SystemExit(f"для сервера {server!r} не задан часовой пояс в SERVER_TIMEZONES")
        file_records, file_bad = load_log(path, SERVER_TIMEZONES[server])
        records.extend(file_records)
        bad_lines.extend(file_bad)

    bad_lines.sort(key=bad_line_key)

    levels = {level: 0 for level in LEVELS}
    hours = {f"{hour:02d}": 0 for hour in range(24)}
    errors: dict[str, int] = {}
    moments: list[datetime] = []

    for moment, level, message in records:
        levels[level] += 1
        moments.append(moment)
        if level == "ERROR":
            hours[f"{moment.astimezone(MSK).hour:02d}"] += 1
            template = re.sub(r"\d+", "<N>", message)
            errors[template] = errors.get(template, 0) + 1

    top_errors = [[template, count] for template, count in
                  sorted(errors.items(), key=error_key)[:5]]

    longest_gap = {"start": "", "end": "", "seconds": 0}
    moments.sort()
    best = -1
    for start, end in zip(moments, moments[1:]):
        seconds = int((end - start).total_seconds())
        if seconds > best:
            best = seconds
            longest_gap = {
                "start": start.astimezone(MSK).isoformat(),
                "end": end.astimezone(MSK).isoformat(),
                "seconds": seconds,
            }

    report = {
        "levels": levels,
        "errors_by_hour_msk": hours,
        "top_errors": top_errors,
        "longest_gap": longest_gap,
        "bad_lines": bad_lines,
    }
    return report, records


def human_duration(seconds: int):
    hours = seconds // 3600
    rest = seconds % 3600
    minutes = rest // 60
    secs = rest % 60
    parts = []
    if hours:
        parts.append(f"{hours} ч")
    if minutes:
        parts.append(f"{minutes} мин")
    if secs or not parts:
        parts.append(f"{secs} с")
    return " ".join(parts)


def render_text(report: dict, records: list[tuple[datetime, str, str]]):
    levels = report["levels"]
    gap = report["longest_gap"]
    bad_lines = report["bad_lines"]
    total = sum(levels.values())

    lines = [
        "ОТЧЁТ ОБ ИНЦИДЕНТЕ",
        "==================",
        "",
        f"Разобрано строк: {total}. Битых строк: {len(bad_lines)}.",
    ]
    if records:
        first = min(moment for moment, _, _ in records).astimezone(MSK)
        last = max(moment for moment, _, _ in records).astimezone(MSK)
        lines.append(f"Период логов (МСК): {first.isoformat()} — {last.isoformat()}.")
    lines.append("")

    lines.append("САМЫЙ ДЛИННЫЙ ПРОСТОЙ")
    if gap["seconds"]:
        lines.append(f"  с {gap['start']} по {gap['end']} (МСК)")
        lines.append(f"  длительность: {human_duration(gap['seconds'])} ({gap['seconds']} с)")
        lines.append("  Дольше всего серверы молчали именно здесь — вероятно, в это время сервис лежал.")
    else:
        lines.append("  Недостаточно строк, чтобы вычислить простой.")
    lines.append("")

    lines.append("УРОВНИ")
    for level in LEVELS:
        lines.append(f"  {level:<8} {levels[level]}")
    lines.append("")

    lines.append("ОШИБКИ ПО ЧАСАМ (МСК), только ERROR")
    for hour, count in report["errors_by_hour_msk"].items():
        bar = "#" * min(count, 60)
        lines.append(f"  {hour}:00  {count:>4}  {bar}")
    lines.append("")

    lines.append("ТОП-5 ОШИБОК, только ERROR")
    if report["top_errors"]:
        for number, (template, count) in enumerate(report["top_errors"], start=1):
            lines.append(f"  {number}. {count:>4}×  {template}")
    else:
        lines.append("  Ошибок уровня ERROR нет.")
    lines.append("")

    lines.append(f"БИТЫЕ СТРОКИ — {len(bad_lines)}")
    if bad_lines:
        for item in bad_lines:
            lines.append(f"  {item['file']}:{item['line_no']} — {item['reason']}")
    else:
        lines.append("  Битая строка ни одна.")
    lines.append("")

    return "\n".join(lines)


def main() -> None:
    report, records = build_report()
    REPORT_JSON.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n",
                           encoding="utf-8")
    REPORT_TXT.write_text(render_text(report, records), encoding="utf-8")
    print(f"Готово: {REPORT_JSON.name}, {REPORT_TXT.name}")


if __name__ == "__main__":
    main()
