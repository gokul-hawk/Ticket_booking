import os
from pymongo import MongoClient

client = MongoClient(os.environ.get("MONGODB_URI", "mongodb://localhost:27017/"))
db = client["theater_booking"]
seats_col = db["seats"]

def initialize_db():
    if seats_col.count_documents({}) == 0:
        initial_seats = []
        for movie in ["Inception", "The Matrix", "Interstellar"]:
            for time in ["18:00", "21:00"]:
                for seat_num in range(1, 21):
                    initial_seats.append({
                        "movie": movie,
                        "time": time,
                        "seat_number": f"A{seat_num}",
                        "status": "available",
                        "user": None
                    })
        seats_col.insert_many(initial_seats)

def get_movies():
    return list(seats_col.distinct("movie"))

def get_times(movie):
    return list(seats_col.distinct("time", {"movie": movie}))

def get_available_seats(movie, time):
    seats = seats_col.find({"movie": movie, "time": time, "status": "available"})
    return [s["seat_number"] for s in seats]

def book_seat(movie, time, seat_number, user_name):
    result = seats_col.update_one(
        {"movie": movie, "time": time, "seat_number": seat_number, "status": "available"},
        {"$set": {"status": "booked", "user": user_name}}
    )
    return result.modified_count > 0

def check_seat_status(movie, time, seat_number):
    seat = seats_col.find_one({"movie": movie, "time": time, "seat_number": seat_number})
    if seat:
        return seat["status"]
    return "invalid_seat"
