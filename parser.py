import requests
import csv
import time
from dotenv import load_dotenv
import os

load_dotenv()
API_KEY = os.getenv("TMDB_API_KEY")
BASE_URL = "https://api.themoviedb.org/3"
LANG = "en-US"

def get_movies_by_year(year, page=1):
    url = f"{BASE_URL}/discover/movie"
    params = {
        "api_key": API_KEY, 
        "language": LANG, 
        "page": page,
        "primary_release_year": year,
        "sort_by": "popularity.desc"
    }
    r = requests.get(url, params=params)
    r.raise_for_status()
    return r.json().get("results", [])

def get_movie_details(movie_id):
    url = f"{BASE_URL}/movie/{movie_id}"
    params = {"api_key": API_KEY, "language": LANG, "append_to_response": "credits"}
    r = requests.get(url, params=params)
    r.raise_for_status()
    return r.json()

def fetch_movies_by_years(start_year=2005, end_year=2025, out_file="movies.csv"):
    with open(out_file, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["image_url", "page_url", "title", "descripcion", "year", "genre", "actor", "director", "country"])

        for year in range(start_year, end_year + 1):
            print(f"Парсим {year} год...")
            
            for page in range(1, 7):  # первые 6 страниц каждого года. в каждой странице 20 фильмов в TMDB так
                try:
                    movies = get_movies_by_year(year, page)
                    if not movies:
                        break
                        
                    for m in movies:
                        try:
                            details = get_movie_details(m["id"])
                            image_url = f"https://image.tmdb.org/t/p/w500{details.get('poster_path')}" if details.get("poster_path") else ""
                            page_url = f"https://www.themoviedb.org/movie/{m['id']}"
                            title = details.get("title", "")
                            descripcion = details.get("overview", "")
                            year = details.get("release_date", "")[:4] if details.get("release_date") else ""
                            genres = ", ".join([g["name"] for g in details.get("genres", [])])
                            actors = ", ".join([a["name"] for a in details.get("credits", {}).get("cast", [])[:10]])
                            directors = ", ".join([p["name"] for p in details.get("credits", {}).get("crew", []) if p["job"] == "Director"])
                            country = ", ".join([c["name"] for c in details.get("production_countries", [])])
                            
                            writer.writerow([image_url, page_url, title, descripcion, year, genres, actors, directors, country])
                            
                        except Exception as e:
                            print(f"Ошибка в фильме: {e}")
                        time.sleep(0.2)
                        
                    print(f"  Страница {page} готова")
                    time.sleep(0.5)
                    
                except Exception as e:
                    print(f"Ошибка на странице {page}: {e}")
                    continue

if __name__ == "__main__":
    fetch_movies_by_years(2005, 2025)