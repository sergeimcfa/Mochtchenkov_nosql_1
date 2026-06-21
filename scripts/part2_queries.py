# scripts/part2_queries.py
import os
from pymongo import MongoClient
from dotenv import load_dotenv
import certifi
import pprint

load_dotenv()
MONGO_URI = os.environ["MONGO_URI"]
client = MongoClient(MONGO_URI, tlsCAFile=certifi.where())
db = client["spotify"]

print("=== Завдання 1. Треки для вечірки ===")
party_tracks = list(db["tracks"].find({
    "audio_features.danceability": { "$gt": 0.7 },
    "audio_features.energy": { "$gt": 0.7 },
    "duration_ms": { "$gte": 180000, "$lte": 300000 }
}))
print(f"Знайдено треків для вечірки: {len(party_tracks)}")
# Виведемо один для прикладу
if party_tracks:
    print("Приклад треку:", party_tracks[0]["track_name"], "-", party_tracks[0]["artists"])


print("\n=== Завдання 2. Виконавці, у яких усі треки популярні ===")
popular_artists = list(db["tracks"].aggregate([
    { "$unwind": "$artists" },
    { "$group": {
        "_id": "$artists",
        "track_count": { "$sum": 1 },
        "min_pop": { "$min": "$popularity" },
        "avg_pop": { "$avg": "$popularity" }
    }},
    { "$match": { "track_count": { "$gte": 3 }, "min_pop": { "$gte": 60 } } },
    { "$project": {
        "_id": 0,
        "artist": "$_id",
        "track_count": 1,
        "min_pop": 1,
        "avg_pop": { "$round": ["$avg_pop", 1] }
    }},
    { "$sort": { "avg_pop": -1 } },
    { "$limit": 20 }
]))
print("Топ-20 виконавців:")
pprint.pprint(popular_artists)


print("\n=== Завдання 3. Нетипові треки (Outliers) ===")
outlier_tracks = list(db["tracks"].aggregate([
    { "$group": {
        "_id": "$track_genre",
        "avg_tempo": { "$avg": "$audio_features.tempo" },
        "stdDev": { "$stdDevPop": "$audio_features.tempo" },
        "tracks": { "$push": "$$ROOT" }
    }},
    { "$unwind": "$tracks" },
    { "$addFields": {
        "outlier_threshold": { "$add": ["$avg_tempo", { "$multiply": [2, "$stdDev"] }] }
    }},
    { "$match": {
        "$expr": { "$gt": ["$tracks.audio_features.tempo", "$outlier_threshold"] }
    }},
    { "$group": {
        "_id": "$_id",
        "avg_tempo": { "$first": { "$round": ["$avg_tempo", 1] } },
        "outlier_threshold": { "$first": { "$round": ["$outlier_threshold", 1] } },
        "outlier_tracks": {
            "$push": {
                "track_name": "$tracks.track_name",
                "popularity": "$tracks.popularity",
                "artists": "$tracks.artists",
                "tempo": "$tracks.audio_features.tempo"
            }
        }
    }},
    { "$project": {
        "_id": 0,
        "genre": "$_id",
        "avg_tempo": 1,
        "outlier_threshold": 1,
        "outlier_tracks": { "$slice": ["$outlier_tracks", 2] } # Показуємо тільки 2 треки для прикладу
    }},
    { "$limit": 3 } # Показуємо тільки 3 жанри, щоб не засмічувати термінал
]))
pprint.pprint(outlier_tracks)


print("\n=== Завдання 4: Треки для фонової роботи ===")
background_tracks = list(db["tracks"].find({
    "audio_features.loudness": { "$lt": -10 },
    "audio_features.speechiness": { "$lt": 0.1 },
    "audio_features.instrumentalness": { "$gt": 0.5 },
    "explicit": False
}))
print(f"Знайдено треків для фону: {len(background_tracks)}")
if background_tracks:
    print("Приклад треку:", background_tracks[0]["track_name"], "-", background_tracks[0]["artists"])