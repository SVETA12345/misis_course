# === ВАРИАНТ ===
# ДЗ2 · вариант для: SVETA12345
# Журнал трат из общего чата — как есть. Каждая трата делится поровну
# между её участниками. Компания («все») — все люди из ALIASES.
LOG = """
Оля: дрова 3 069.04, на Татьяну, Олю, Диму и ирину
olya заплатила 1610 за экскурсию, на всех
Оля заплатила 8860.50 ₽ за ужин, на всех
vanya — 2 809, квест, все кроме Ивана и Татьяны
ira: вода и снеки 5777.00р, на ирину, Ваню, Ольгу и Татьяну
Иван заплатил 2 610р за баню, на всех
vanya — 124.03 руб, аквапарк, все кроме Оли, Димы и Вани
оля: дрова 3 069.04 ₽, на Дмитрия, Татьяну, Ольгу и Ирину
Ирина заплатила 7 290 ₽ за прокат лодки, на всех
Оля — 699.00 р, музей, все кроме Вани
ольга: фрукты 693, на Диму, таню, ирину и Ваню
оля: завтрак 4165.64 ₽, на Ольгу, Таню и Ирину
"""

# Как человека могут написать в журнале (ключ — в нижнем регистре)
# → кто это на самом деле.
ALIASES = {
    "дмитрий": "Дмитрий", "дима": "Дмитрий", "дмитрия": "Дмитрий",
    "диму": "Дмитрий", "димы": "Дмитрий", "dima": "Дмитрий",
    "иван": "Иван", "ваня": "Иван", "ивана": "Иван", "ваню": "Иван",
    "вани": "Иван", "vanya": "Иван",
    "ирина": "Ирина", "ира": "Ирина", "ирину": "Ирина", "иру": "Ирина",
    "ирины": "Ирина", "иры": "Ирина", "ira": "Ирина",
    "ольга": "Ольга", "оля": "Ольга", "ольгу": "Ольга", "олю": "Ольга",
    "ольги": "Ольга", "оли": "Ольга", "olya": "Ольга",
    "татьяна": "Татьяна", "таня": "Татьяна", "татьяну": "Татьяна",
    "таню": "Татьяна", "татьяны": "Татьяна", "тани": "Татьяна",
    "tanya": "Татьяна",
}
# === КОНЕЦ ВАРИАНТА ===

import re

ALL_PEOPLE = set(ALIASES.values())

NUMBER = r"(?:\d{1,3}(?: \d{3})+|\d+)(?:\.\d{2})?"
AMOUNT_RE = re.compile(r"(?P<num>" + NUMBER + r")(?:\s?(?:руб|₽|р))?")


def to_kopeks(text):
    text = text.replace(" ", "")
    if "." in text:
        rub, kop = text.split(".", 1)
        kop = (kop + "00")[:2]
        return int(rub) * 100 + int(kop)
    return int(text) * 100


def resolve(name):
    return ALIASES[name.strip().lower()]


def split_names(text):
    chunks = [c.strip() for c in text.strip().split(",")]
    result = []
    for i, c in enumerate(chunks):
        if i == len(chunks) - 1:
            result.extend(x.strip() for x in c.split(" и "))
        else:
            result.append(c)
    return result


def parse_line(line):
    line = line.strip()
    m = AMOUNT_RE.search(line)
    amount = to_kopeks(m.group("num"))
    prefix = line[:m.start()]
    tail = line[m.end():]

    if "заплатил" in prefix:
        payer = re.split(r"заплатил[аи]?", prefix)[0].strip()
        participants = set(ALL_PEOPLE)
    elif "—" in prefix:
        payer = prefix.split("—")[0].strip()
        excluded = tail.split("все кроме", 1)[1]
        participants = set(ALL_PEOPLE) - {resolve(n) for n in split_names(excluded)}
    else:
        payer = prefix.split(":")[0].strip()
        names = tail.split("на ", 1)[1]
        participants = {resolve(n) for n in split_names(names)}

    return resolve(payer), amount, frozenset(participants)


def fmt(k):
    sign = "-" if k < 0 else ""
    a = abs(k)
    return f"{sign}{a // 100}.{a % 100:02d}"


def main():
    expenses = []
    seen = set()
    for raw in LOG.split("\n"):
        line = raw.strip()
        if not line:
            continue
        expense = parse_line(line)
        if expense in seen:
            continue
        seen.add(expense)
        expenses.append(expense)

    balances = {name: 0 for name in ALL_PEOPLE}
    for payer, amount, participants in expenses:
        n = len(participants)
        base, rem = divmod(amount, n)
        ordered = sorted(participants)
        for i, name in enumerate(ordered):
            balances[name] -= base + (1 if i < rem else 0)
        balances[payer] += amount

    print("Балансы (руб; + = ему должны, - = он должен):")
    for name in sorted(balances):
        print(f"  {name}: {fmt(balances[name])}")

    payers = {payer for payer, _, _ in expenses}
    never_paid = set(ALL_PEOPLE) - payers
    in_all = set(ALL_PEOPLE)
    for _, _, participants in expenses:
        in_all &= participants

    print("Ни разу не платили:", sorted(never_paid))
    print("Участвовали во всех тратах:", sorted(in_all))

    debtors = sorted([(bal, name) for name, bal in balances.items() if bal < 0])
    creditors = sorted([(bal, name) for name, bal in balances.items() if bal > 0], reverse=True)

    transfers = []
    i = 0
    j = 0
    while i < len(debtors) and j < len(creditors):
        d_bal, debtor = debtors[i]
        c_bal, creditor = creditors[j]
        amount = min(-d_bal, c_bal)
        transfers.append((debtor, creditor, amount))
        d_bal += amount
        c_bal -= amount
        if d_bal == 0:
            i += 1
        else:
            debtors[i] = (d_bal, debtor)
        if c_bal == 0:
            j += 1
        else:
            creditors[j] = (c_bal, creditor)

    transfers.sort()
    print("Переводы (кто -> кому -> сколько, руб):")
    for debtor, creditor, amount in transfers:
        print(f"  {debtor} -> {creditor} -> {fmt(amount)}")


if __name__ == "__main__":
    main()