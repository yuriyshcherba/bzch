#!/usr/bin/env python3
"""Сборка карты: встраивает data/forests.csv и data/belarus_regions.geojson в index.html.

Запуск из папки проекта:  python3 build.py
После этого index.html снова открывается двойным кликом, без интернета.
"""
import csv
import io
import json
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parent
CSV_PATH = ROOT / "data" / "forests.csv"
GEO_PATH = ROOT / "data" / "belarus_regions.geojson"
HTML_PATH = ROOT / "index.html"

# Обязательные столбцы таблицы (порядок как в шаблоне)
COLUMNS = [
    "region", "year", "forest_cover_pct", "forest_area_th_ha", "dominant_species",
    "share_pine", "share_spruce", "share_birch", "share_alder", "share_oak", "share_other",
    "age_young", "age_middle", "age_premature", "age_mature",
    "harvest_mln_m3", "protected_share_pct", "fires_count", "fires_area_ha", "radiation_pct",
    "source", "note",
]
REGIONS = ["Беларусь", "Брестская область", "Витебская область", "Гомельская область",
           "Гродненская область", "Минская область", "Могилёвская область", "город Минск"]
NUMERIC = [c for c in COLUMNS if c not in ("region", "year", "dominant_species", "source", "note")]


def demo_rows():
    """Явно условные значения для режима ?demo=1 (только если таблица пустая)."""
    rows = {}
    for i, name in enumerate(REGIONS):
        k = (i * 37) % 11  # простой детерминированный разброс
        rows[name] = {
            "year": "2025", "forest_cover_pct": str(30 + k * 1.5), "forest_area_th_ha": str(900 + k * 80),
            "dominant_species": ["сосна", "берёза", "ель", "сосна", "ольха", "сосна", "дуб", "сосна"][i],
            "share_pine": str(40 + k), "share_spruce": "10", "share_birch": str(25 - k), "share_alder": "12",
            "share_oak": "5", "share_other": str(8), "age_young": "18", "age_middle": str(36 - k),
            "age_premature": "25", "age_mature": str(21 + k), "harvest_mln_m3": str(2 + k * 0.4),
            "protected_share_pct": str(8 + k), "fires_count": str(40 + k * 12), "fires_area_ha": str(60 + k * 30),
            "radiation_pct": str(k * 4), "source": "Условные значения для проверки оформления",
            "note": "Демонстрационные данные",
        }
    return rows


def put(html, name, code):
    """Заменяет содержимое между /*DATA:имя*/ и /*END*/."""
    pattern = r"/\*DATA:" + name + r"\*/.*?/\*END\*/"
    if not re.search(pattern, html, flags=re.S):
        sys.exit(f"В index.html не найдена метка /*DATA:{name}*/")
    code = code.replace("</", "<\\/")  # чтобы строка не закрыла тег <script>
    return re.sub(pattern, lambda m: f"/*DATA:{name}*/{code}/*END*/", html, flags=re.S)


def main():
    # 1. Таблица: если её нет — создаём пустой шаблон
    if not CSV_PATH.exists() or not CSV_PATH.read_text("utf-8-sig").strip():
        CSV_PATH.parent.mkdir(exist_ok=True)
        template = ",".join(COLUMNS) + "\n" + "".join(r + "," * (len(COLUMNS) - 1) + "\n" for r in REGIONS)
        CSV_PATH.write_text(template, "utf-8")
        print("Создан шаблон data/forests.csv — заполните его и запустите сборку снова.")
    csv_text = CSV_PATH.read_text("utf-8-sig")

    # 2. Проверка столбцов и заполненности
    reader = csv.DictReader(io.StringIO(csv_text))
    rows = list(reader)
    missing = [c for c in COLUMNS if c not in (reader.fieldnames or [])]
    if missing:
        print("Внимание: в таблице не хватает столбцов:", ", ".join(missing))
    filled = any((r.get(c) or "").strip() for r in rows for c in NUMERIC)
    print("Таблица заполнена." if filled else "Таблица пустая: доступен демо-режим index.html?demo=1")

    # 3. Границы областей
    geo = json.loads(GEO_PATH.read_text("utf-8"))
    print("Областей в файле границ:", len(geo["features"]))

    # 4. Встраивание в index.html
    html = HTML_PATH.read_text("utf-8")
    html = put(html, "CSV", "const CSV_TEXT = " + json.dumps(csv_text, ensure_ascii=False) + ";")
    html = put(html, "GEO", "const GEO = " + json.dumps(geo, ensure_ascii=False, separators=(",", ":")) + ";")
    demo = "null" if filled else json.dumps(demo_rows(), ensure_ascii=False)
    html = put(html, "DEMO", "const DEMO = " + demo + ";")
    HTML_PATH.write_text(html, "utf-8")
    print("Готово: index.html обновлён.")


if __name__ == "__main__":
    main()
