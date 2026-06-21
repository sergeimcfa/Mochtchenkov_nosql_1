# scripts/part3_analytics.py
import os
from pymongo import MongoClient
from dotenv import load_dotenv
import certifi
import pprint

load_dotenv()
MONGO_URI = os.environ["MONGO_URI"]
client = MongoClient(MONGO_URI, tlsCAFile=certifi.where())
db = client["spotify"]

print("=== Завдання 1. Топ-10 виконавців за середньою популярністю ===")
top_artists = list(db["tracks"].aggregate([
    { "$unwind": "$artists" },
    { "$group": {
        "_id": "$artists",
        "track_count": { "$sum": 1 },
        "avg_pop": { "$avg": "$popularity" }
    }},
    { "$match": { "track_count": { "$gte": 5 } } },
    { "$sort": { "avg_pop": -1 } },
    { "$limit": 10 },
    { "$project": { "_id": 0, "artist": "$_id", "avg_popularity": { "$round": ["$avg_pop", 1] } } }
]))
pprint.pprint(top_artists)


print("\n=== Завдання 2. Розподіл треків за настроєм ===")
mood_distribution = list(db["tracks"].aggregate([
    { "$addFields": {
        "mood": {
            "$switch": {
                "branches": [
                    { "case": { "$and": [ { "$gte": ["$audio_features.valence", 0.5] }, { "$gte": ["$audio_features.energy", 0.5] } ] }, "then": "happy" },
                    { "case": { "$and": [ { "$lt": ["$audio_features.valence", 0.5] }, { "$gte": ["$audio_features.energy", 0.5] } ] }, "then": "angry" },
                    { "case": { "$and": [ { "$gte": ["$audio_features.valence", 0.5] }, { "$lt": ["$audio_features.energy", 0.5] } ] }, "then": "calm" },
                    { "case": { "$and": [ { "$lt": ["$audio_features.valence", 0.5] }, { "$lt": ["$audio_features.energy", 0.5] } ] }, "then": "sad" }
                ],
                "default": "unknown"
            }
        }
    }},
    { "$group": { "_id": "$mood", "count": { "$sum": 1 } } },
    { "$project": { "_id": 0, "mood": "$_id", "count": 1 } }
]))
pprint.pprint(mood_distribution)


print("\n=== Завдання 3. Найбільш «танцювальний» жанр ===")
danceable_genres = list(db["tracks"].aggregate([
    { "$group": {
        "_id": "$track_genre",
        "avg_danceability": { "$avg": "$audio_features.danceability" },
        "avg_energy": { "$avg": "$audio_features.energy" },
        "avg_valence": { "$avg": "$audio_features.valence" },
        "track_count": { "$sum": 1 }
    }},
    { "$match": { "track_count": { "$gte": 100 } } },
    { "$sort": { "avg_danceability": -1 } },
    { "$project": {
        "_id": 0,
        "genre": "$_id",
        "avg_danceability": { "$round": ["$avg_danceability", 3] },
        "avg_energy": { "$round": ["$avg_energy", 3] },
        "avg_valence": { "$round": ["$avg_valence", 3] },
        "track_count": 1
    }}
]))
if danceable_genres:
    print("Топ-1 танцювальний жанр:")
    pprint.pprint(danceable_genres[0])