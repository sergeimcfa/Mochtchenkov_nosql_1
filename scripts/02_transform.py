# scripts/02_transform.py
import os
from pymongo import MongoClient
from dotenv import load_dotenv
import certifi
import pprint

load_dotenv()

MONGO_URI = os.environ["MONGO_URI"]
client = MongoClient(MONGO_URI, tlsCAFile=certifi.where())
db = client["spotify"]

print("Починаємо трансформацію даних... Це може зайняти хвилину.")

# Видаляємо стару колекцію, якщо вона існує
db["tracks"].drop()

# Описуємо правила трансформації (Aggregation Pipeline)
pipeline = [
    {
        "$project": {
            "_id": 0,
            "track_id": 1,
            "track_name": 1,
            "album_name": 1,
            "explicit": 1,
            "popularity": 1,
            "duration_ms": 1,
            "track_genre": 1,
            "artists": {
                "$map": {
                    "input": { "$split": ["$artists", ";"] },
                    "as": "artist",
                    "in": { "$trim": { "input": "$$artist" } }
                }
            },
            "audio_features": {
                "danceability": "$danceability",
                "energy": "$energy",
                "loudness": "$loudness",
                "speechiness": "$speechiness",
                "acousticness": "$acousticness",
                "instrumentalness": "$instrumentalness",
                "liveness": "$liveness",
                "valence": "$valence",
                "tempo": "$tempo",
                "key": "$key",
                "mode": "$mode",
                "time_signature": "$time_signature"
            },
            "duration_sec": { "$round": [{ "$divide": ["$duration_ms", 1000] }, 1] },
            "popularity_tier": {
                "$switch": {
                    "branches": [
                        { "case": { "$gte": ["$popularity", 70] }, "then": "high" },
                        { "case": { "$and": [{ "$gte": ["$popularity", 40] }, { "$lt": ["$popularity", 70] }] }, "then": "medium" },
                        { "case": { "$lt": ["$popularity", 40] }, "then": "low" }
                    ],
                    "default": "unknown"
                }
            }
        }
    },
    # Записуємо результат у нову колекцію
    { "$out": "tracks" }
]

# Запускаємо трансформацію
db["tracks_raw"].aggregate(pipeline)

print(f"Трансформація успішна! Кількість документів у колекції tracks: {db['tracks'].count_documents({})}")
print("\nПриклад нового документа:")
pprint.pprint(db["tracks"].find_one())