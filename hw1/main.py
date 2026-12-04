# === ВАРИАНТ ===
# ДЗ1 · вариант для: SVETA12345
# Календарь вашей планеты. Годы считаются с нулевого.
#
# Високосность: год високосный, если делится на LEAP_A, кроме тех,
# что делятся на LEAP_B, но делящиеся на LEAP_C — снова високосные.
LEAP_A = 4
LEAP_B = 68
LEAP_C = 340

# Месяцы по порядку: (название, дней в обычный год, дней в високосный год).
# Пользователь вводит номер месяца, первый месяц — номер 1.
MONTHS = [
    ("гушань", 36, 36),
    ("Бигой", 38, 38),
    ("Дабирерь", 34, 34),
    ("ШИПИНАРЬ", 31, 31),
    ("Базисан", 25, 25),
    ("Ниван", 38, 38),
    ("Вузарь", 29, 29),
    ("Лилер", 21, 21),
    ("Полодарь", 21, 21),
    ("  Кижор  ", 26, 28),
    ("Великовитинидарь", 24, 24),
    ("Бизурирь", 22, 22),
    ("Рашоль", 22, 22),
    ("Редона", 21, 22),
    ("Ралетень", 26, 26),
]

# Дни недели по порядку. Сколько названий — столько дней в неделе.
WEEKDAYS = [
    "Нудонка", "Модод", "Сешитень", "Семад", "Риник", "Зукеца", "Жерадник",
]

# Каким днём недели было 1-е число первого месяца года 0:
# индекс в списке WEEKDAYS (считая с нуля).
FIRST_WEEKDAY = 4

# Проверьте себя:
#   год 3128 — не високосный, в нём 414 дней;
#   год 3400 — високосный, в нём 417 дней;
#   1-е число месяца №11 в 2079 году — Жерадник.
# === КОНЕЦ ВАРИАНТА ===

def is_leap(year: int):
    return year % LEAP_A == 0 and (year % LEAP_B != 0 or year % LEAP_C == 0)


NORMAL_DAYS = sum(month[1] for month in MONTHS)
LEAP_DAYS = sum(month[2] for month in MONTHS)
EXTRA_DAYS = LEAP_DAYS - NORMAL_DAYS


def days_in_year(year: int):
    return LEAP_DAYS if is_leap(year) else NORMAL_DAYS


def leap_years_before(year: int):
    count = 0
    for y in range(year):
        if is_leap(y):
            count += 1
    return count


def _days_word(n: int):
    if n % 10 == 1 and n % 100 != 11:
        return "день"
    if n % 10 in (2, 3, 4) and n % 100 not in (12, 13, 14):
        return "дня"
    return "дней"


def print_calendar(year: int, month: int):
    if month < 1 or month > len(MONTHS):
        print("такого месяца нет")
        return

    weekdays = [w.strip() for w in WEEKDAYS]
    col = max(len(w) for w in weekdays)
    n_wd = len(weekdays)

    name = MONTHS[month - 1][0].strip().capitalize()
    n_days = MONTHS[month - 1][2] if is_leap(year) else MONTHS[month - 1][1]

    days_before = NORMAL_DAYS * year + EXTRA_DAYS * leap_years_before(year)
    for i in range(month - 1):
        days_before += MONTHS[i][2] if is_leap(year) else MONTHS[i][1]
    first = (FIRST_WEEKDAY + days_before) % n_wd

    width = n_wd * col + (n_wd - 1)
    print(f"{name} {year}".center(width))
    print(" ".join(w.rjust(col) for w in weekdays))

    cells = [" " * col] * first + [str(d).rjust(col) for d in range(1, n_days + 1)]
    for i in range(0, len(cells), n_wd):
        print(" ".join(cells[i:i + n_wd]).rstrip())


def main():
    year = int(input("Введите год: "))
    if is_leap(year):
        print("високосный")
    else:
        print("не високосный")
    total = days_in_year(year)
    print(f"в нём {total} {_days_word(total)}")
    month = int(input("Введите номер месяца: "))
    print_calendar(year, month)


if __name__ == "__main__":
    main()