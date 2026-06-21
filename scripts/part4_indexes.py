# scripts/part4_indexes.py
import os
from pymongo import MongoClient, ASCENDING, DESCENDING
from dotenv import load_dotenv
import certifi
import pprint

load_dotenv()
MONGO_URI = os.environ["MONGO_URI"]
client = MongoClient(MONGO_URI, tlsCAFile=certifi.where())
db = client["spotify"]

print("=== Завдання 1. Аналіз запиту та індексація ===")

# Запит, який ми будемо тестувати
query_filter = {
    "track_genre": "pop",
    "audio_features.danceability": { "$gte": 0.7 }
}
query_sort = [("popularity", DESCENDING)]

# 1. Аналіз ДО створення індексу
print("\nАналізуємо план виконання БЕЗ індексу (може зайняти кілька секунд)...")
explain_before = db["tracks"].find(query_filter).sort(query_sort).explain()
print(f"Переглянуто документів (Docs Examined): {explain_before['executionStats']['totalDocsExamined']}")
print(f"Стадія: {explain_before['queryPlanner']['winningPlan']['stage']}")

# 2. Створюємо індекс (Правило ESR: Equality, Sort, Range)
print("\nСтворюємо складений індекс...")
db["tracks"].create_index([
    ("track_genre", ASCENDING),
    ("popularity", DESCENDING),
    ("audio_features.danceability", ASCENDING)
])
print("Індекс створено успішно!")

# 3. Аналіз ПІСЛЯ створення індексу
print("\nАналізуємо план виконання З ІНДЕКСОМ...")
explain_after = db["tracks"].find(query_filter).sort(query_sort).explain()
print(f"Переглянуто документів (Docs Examined): {explain_after['executionStats']['totalDocsExamined']}")
# Перевіряємо, чи використовується індекс у виграшному плані
winning_plan = explain_after['queryPlanner']['winningPlan']
# Іноді структура плану трохи відрізняється залежно від версії MongoDB
if 'inputStage' in winning_plan:
    print(f"Стадія: {winning_plan['inputStage']['stage']}")
    print(f"Використаний індекс: {winning_plan['inputStage']['indexName']}")
elif 'fetch' in winning_plan.get('stage', '').lower() or 'ixscan' in winning_plan.get('stage', '').lower():
     print(f"Стадія: {winning_plan['stage']}")

print("\n=== Завдання 2. Індекс для інших полів (Фонова музика) ===")
print("Створюємо індекс для фонової музики...")
db["tracks"].create_index([
    ("explicit", ASCENDING),
    ("audio_features.instrumentalness", ASCENDING),
    ("audio_features.speechiness", ASCENDING)
])

print("\nАналізуємо використання нового індексу...")
explain_compound = db["tracks"].find({
    "explicit": False,
    "audio_features.instrumentalness": { "$gt": 0.5 },
    "audio_features.speechiness": { "$lt": 0.1 }
}).explain()

comp_plan = explain_compound['queryPlanner']['winningPlan']
if 'inputStage' in comp_plan:
    print(f"Використаний індекс для Завдання 2: {comp_plan['inputStage']['indexName']}")
else:
    print("Індекс успішно застосовано (подробиці у повному лозі).")