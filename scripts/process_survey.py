#!/usr/bin/env python3
"""Aggregate survey Excel into data.json for the Moscow aesthetics map."""
import json
import math
import re
from collections import defaultdict
from pathlib import Path

from openpyxl import load_workbook

ROOT = Path(__file__).resolve().parents[1]
XLSX = ROOT / "survey.xlsx"
OUT = ROOT / "data.json"

DISTRICTS = ["ЦАО", "ЗАО", "ЮЗАО", "ЮАО", "ЮВАО", "ВАО", "СВАО", "САО", "СЗАО"]
SKIP_DISTRICT = {"другое", "затрудняюсь ответить", "затрудняюсь назвать"}

DISTRICT_CENTERS = {
    "ЦАО": [55.7558, 37.6173],
    "ЗАО": [55.7250, 37.4160],
    "ЮЗАО": [55.6500, 37.5500],
    "ЮАО": [55.6100, 37.6800],
    "ЮВАО": [55.7000, 37.7800],
    "ВАО": [55.7800, 37.8200],
    "СВАО": [55.8500, 37.6500],
    "САО": [55.8400, 37.5200],
    "СЗАО": [55.8200, 37.4300],
}

SKIP_VALUES = {
    "затрудняюсь ответить",
    "затрудняюсь назвать точное название, но такая эстетика есть",
    "затрудняюсь назвать",
    "не знаю ничего из перечисленного",
    "знаю все из перечисленного",
    "не знаю ничего",
    "другое",
}

DESCRIPTIONS = {
    "Slavic core": "Эстетика, вдохновлённая славянским фольклором, деревенским бытом, вышивкой и природой средней полосы.",
    "Ваби саби": "Японская эстетика неидеальности и естественности: приглушённые тона, простота, внимание к деталям.",
    "Бохо": "Свободный эклектичный стиль: этнические мотивы, многослойность, натуральные ткани и украшения.",
    "Dark academia": "Интеллектуальная эстетика в духе кампусов и классики: тёмные тона, винтаж, книги, готика.",
    "Model off duty (минимализм 90-х)": "Минималистичный off-duty look моделей 90-х: базовые вещи, нейтральная палитра.",
    "Hope/dream core": "Светлая мечтательная эстетика: пастель, облака, мягкий свет и ощущение надежды.",
    "Tennis core": "Спортивно-элегантный стиль тенниса: поло, юбки, белый и неоновый акцент.",
    "Mediaeval/Castle core": "Средневековые и замковые мотивы: платья, металл, готические силуэты.",
    "Office core": "Офисная эстетика: строгие костюмы, рубашки, лаконичный деловой гардероб.",
    "Coquette core": "Романтичный кокетливый стиль: банты, кружева, розовые и кремовые оттенки.",
    "Ballet core": "Балетная эстетика: пачки, легинсы, грация и нежные пастельные тона.",
    "Barbie": "Яркий гламур в духе Barbie: розовый, блеск, игривость и поп-культура.",
    "Cottage core": "Деревенская идиллия: пикники, цветы, вязаные вещи и уютный рустик.",
    "Tradwife core": "Традиционный домашний образ: фартуки, выпечка, «домашняя» женственность.",
    "Fisherman core": "Морской и рыбацкий стиль: свитеры, канаты, природные текстуры.",
    "Indie kid/kidcore": "Инди и kidcore: яркие принты, ностальгия по 2000-м, игривый микс.",
    "Indie sleaze": "Грязный гламур indie sleaze: вечеринки, блёстки, контрастный макияж.",
    "Mermaid core": "Морская фантазия: перламутр, бирюза, переливы и романтика океана.",
    "Underconcumption core": "Осознанное потребление: минимум вещей, second-hand, практичность.",
    "Y2K": "Ностальгия по 2000-м: блёстки, низкая посадка, металлик и цифровая эстетика.",
    "Nostalgia core": "Эстетика ностальгии: винтаж, старые фото, тёплые воспоминания.",
    "Нишевая эстетика": "Узкоспециализированные интернет-эстетики вне мейнстрима.",
    "Clowncore": "Клоунский и карнавальный стиль: яркие цвета, гротеск, ирония.",
    "Cowboycore": "Ковбойская эстетика: джинсы, ковбойские сапоги, кожа и прерии.",
    "Fairycore": "Фееричная эстетика: крылья, цветы, лес и волшебство.",
    "Нормисы": "«Нормальные» подростки без яркой субкультурной идентичности, массовый стиль.",
    "Оффники": "Околофутбольные группы, спортивная одежда, агрессивный уличный стиль.",
    "Анимешники": "Поклонники аниме и японской поп-культуры, узнаваемый визуальный код.",
    "Скейтеры": "Скейт-сообщество: доски, уличная мода, парки и площадки.",
    "Тусовщики": "Ночная тусовочная молодёжь, клубы и вечеринки.",
    "Нефоры": "Альтернативная неформальная молодёжь, чёрная одежда, контраст массовому.",
    "Гики": "Увлечённые технологиями, игры, комиксы, фанатские сообщества.",
    "Панки/эмо": "Панк и эмо: яркие волосы, контраст, музыкальная идентичность.",
    "Хиппи": "Мир, природа, этника, фестивали и антиконформизм.",
    "Косплееры": "Костюмированные перевоплощения персонажей из игр и аниме.",
    "Альтушки": "Альтернативные девушки: тёмный макияж, цепи, эстетика TikTok-alt.",
    "Усачи": "Усачи — молодёжная субкультура с характерным стилем и жаргоном.",
    "Квадроберы/Фурри": "Квадробика или фурри-сообщество, костюмы и ролевая идентичность.",
    "Геймеры": "Игровое сообщество: киберспорт, стримы, мерч игр.",
    "Clean girls": "Минималистичный «чистый» образ: ухоженность, нейтральные тона.",
    "Стиляги": "Модники, внимание к брендам и трендам уличной моды.",
    "Блогеры": "Контент-мейкеры, визуальный бренд и соцсети как идентичность.",
    "Спортивные фанаты": "Фанаты спортивных клубов, атрибутика и коллективные ритуалы.",
}


def slugify(name: str) -> str:
    s = name.strip().lower()
    s = re.sub(r"[^\w\s-]", "", s, flags=re.UNICODE)
    s = re.sub(r"[\s/]+", "_", s)
    return s[:60] or "item"


def is_selected(val) -> bool:
    if val is None:
        return False
    s = str(val).strip()
    if not s:
        return False
    if s.lower() in SKIP_VALUES:
        return False
    return True


def col_name(header: str) -> str:
    s = str(header)
    if " / " in s:
        return s.split(" / ", 1)[-1].strip()
    return s.strip()


def main():
    wb = load_workbook(XLSX, read_only=True, data_only=True)
    ws = wb["Sheet"]
    rows_iter = ws.iter_rows(values_only=True)
    header = list(next(rows_iter))

    sub_self = [
        (i, col_name(header[i]))
        for i, h in enumerate(header)
        if h and "К какой именно субкультуре" in str(h) and "/" in str(h)
    ]
    sub_aware = [
        (i, col_name(header[i]))
        for i, h in enumerate(header)
        if h
        and "распространенные молодежные сообщества" in str(h)
        and "/" in str(h)
    ]
    aes_close = [
        (i, col_name(header[i]))
        for i, h in enumerate(header)
        if h and "Какая эстетика вам наиболее близка" in str(h) and "/" in str(h)
    ]
    aes_worn = [
        (i, col_name(header[i]))
        for i, h in enumerate(header)
        if h and str(h).startswith("В какой эстетике они одеты") and "/" in str(h)
    ]
    aes_aware = [
        (i, col_name(header[i]))
        for i, h in enumerate(header)
        if h
        and "Ниже перечислены эстетики" in str(h)
        and "/" in str(h)
    ]

    dist_aes_cols = {
        DISTRICTS[j]: i
        for j, i in enumerate(range(152, 161))
        if j < len(DISTRICTS)
    }
    dist_sub_cols = {
        DISTRICTS[j]: i
        for j, i in enumerate(range(163, 172))
        if j < len(DISTRICTS)
    }

    global_weight = defaultdict(int)
    local_weight = defaultdict(int)  # (name, category, district) -> count
    all_districts = defaultdict(set)  # item key -> districts
    item_meta = {}  # key -> {name, category}

    n_respondents = 0

    for row in rows_iter:
        n_respondents += 1

        subs_row = set()
        for idx, name in sub_self:
            if is_selected(row[idx]):
                subs_row.add(name)
                key = (name, "subculture")
                global_weight[key] += 1
                item_meta[key] = {"name": name, "category": "subculture"}
        for idx, name in sub_aware:
            if is_selected(row[idx]):
                subs_row.add(name)
                item_meta.setdefault(
                    (name, "subculture"), {"name": name, "category": "subculture"}
                )

        aes_row = set()
        for idx, name in aes_close:
            if is_selected(row[idx]):
                aes_row.add(name)
                key = (name, "aesthetic")
                global_weight[key] += 1
                item_meta[key] = {"name": name, "category": "aesthetic"}
        for idx, name in aes_worn:
            if is_selected(row[idx]):
                aes_row.add(name)
                item_meta.setdefault(
                    (name, "aesthetic"), {"name": name, "category": "aesthetic"}
                )

        # local: subcultures x subculture districts
        def district_selected(idx):
            v = row[idx]
            if v is None:
                return False
            s = str(v).strip()
            if s.lower() in SKIP_DISTRICT:
                return False
            return is_selected(v) or s in DISTRICTS

        sub_dists = [d for d, idx in dist_sub_cols.items() if district_selected(idx)]
        for name in subs_row:
            key = (name, "subculture")
            item_meta[key] = {"name": name, "category": "subculture"}
            for d in sub_dists:
                local_weight[(name, "subculture", d)] += 1
                all_districts[key].add(d)

        # local: aesthetics x aesthetic districts
        aes_dists = [d for d, idx in dist_aes_cols.items() if district_selected(idx)]
        for name in aes_row:
            key = (name, "aesthetic")
            item_meta[key] = {"name": name, "category": "aesthetic"}
            for d in aes_dists:
                local_weight[(name, "aesthetic", d)] += 1
                all_districts[key].add(d)

    wb.close()

    items = []
    id_map = {}
    for key, meta in sorted(item_meta.items(), key=lambda x: x[1]["name"]):
        name, cat = key
        iid = slugify(name) + ("_sub" if cat == "subculture" else "_aes")
        if iid in id_map:
            iid = f"{iid}_{len(id_map)}"
        id_map[key] = iid
        districts_sorted = sorted(all_districts.get(key, []))
        desc = DESCRIPTIONS.get(
            name,
            f"{'Субкультура' if cat == 'subculture' else 'Эстетика'} «{name}» по данным опроса московской молодёжи.",
        )
        w = global_weight.get(key, 0)
        has_local = any(
            local_weight.get((name, cat, d), 0) > 0 for d in DISTRICT_CENTERS
        )
        if w == 0 and not has_local:
            continue
        items.append(
            {
                "id": iid,
                "name": name,
                "category": cat,
                "description": desc,
                "weight": w,
                "districts": districts_sorted,
            }
        )

    markers = []
    for (name, cat, district), lw in local_weight.items():
        if district not in DISTRICT_CENTERS or lw <= 0:
            continue
        key = (name, cat)
        iid = id_map.get(key)
        if not iid:
            continue
        markers.append(
            {
                "itemId": iid,
                "district": district,
                "localWeight": lw,
            }
        )

    # assign spread positions per district
    by_district = defaultdict(list)
    for m in markers:
        by_district[m["district"]].append(m)

    for district, group in by_district.items():
        center = DISTRICT_CENTERS[district]
        n = len(group)
        for i, m in enumerate(group):
            angle = (2 * math.pi * i) / max(n, 1)
            r = 0.012 + (i % 3) * 0.004
            m["lat"] = center[0] + r * math.cos(angle)
            m["lng"] = center[1] + r * math.sin(angle)

    aes_by_district = defaultdict(set)
    sub_by_district = defaultdict(set)
    for (name, cat, district), lw in local_weight.items():
        if district not in DISTRICT_CENTERS or lw <= 0:
            continue
        if cat == "aesthetic":
            aes_by_district[district].add(name)
        else:
            sub_by_district[district].add(name)

    districts_payload = {}
    for d, c in DISTRICT_CENTERS.items():
        ac = len(aes_by_district[d])
        sc = len(sub_by_district[d])
        districts_payload[d] = {
            "name": d,
            "lat": c[0],
            "lng": c[1],
            "aestheticsCount": ac,
            "subculturesCount": sc,
            "totalCount": ac + sc,
        }

    payload = {
        "meta": {
            "source": "Социологический опрос, май 2026",
            "totalRespondents": n_respondents,
            "generated": "2026-05-18",
        },
        "districts": districts_payload,
        "items": items,
        "markers": markers,
    }

    OUT.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    data_js = ROOT / "data.js"
    data_js.write_text(
        "const DATA = " + json.dumps(payload, ensure_ascii=False) + ";\n",
        encoding="utf-8",
    )
    print(
        f"Wrote {OUT} and {data_js}: {len(items)} items, "
        f"{len(markers)} markers, N={n_respondents}"
    )


if __name__ == "__main__":
    main()
    import subprocess
    import sys

    icons_script = Path(__file__).resolve().parent / "build_icons.py"
    if icons_script.exists():
        subprocess.run([sys.executable, str(icons_script)], check=False)
