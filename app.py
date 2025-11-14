# для среды вывод 10 рандомных фильмов
# import streamlit as st

# import pandas as pd
# import random

# @st.cache_data
# def load_data(file_path="movies.csv"):
#     df = pd.read_csv(file_path)
#     return df

# df = load_data()

# st.title("Random movies")

# if st.button("Show 10 random movies"):
#     sample = df.sample(10)  # случайные 10 фильмов
#     for idx, row in sample.iterrows():
#         st.subheader(row['title'])
#         st.write(row['descripcion'])
#         st.markdown("---")

import streamlit as st
from qdrant_client import QdrantClient
from sentence_transformers import SentenceTransformer
from qdrant_client.models import Filter, FieldCondition, MatchValue, MatchAny
import pandas as pd
import os

@st.cache_resource
def load_model():
    return SentenceTransformer("sentence-transformers/paraphrase-multilingual-mpnet-base-v2")

@st.cache_resource
def load_qdrant():
    return QdrantClient(path="qdrant_db")

# Загружаем один раз
model = load_model()
client = load_qdrant()

# Интерфейс
st.title("Smart movie search")

# Поиск по описанию
query = st.text_input("Describe the movie you want to find", 
                     placeholder="a vampire comedy, a space movie...")

# Получаем уникальные значения для фильтров из базы
@st.cache_data
def get_filter_options():
    # Берем достаточно точек чтобы получить репрезентативные данные
    results, _ = client.scroll(
        collection_name="demo_collection",
        limit=1000,
        with_payload=True
    )
    
    genres = set()
    years = set()
    countries = set()
    directors = set()
    
    for point in results:
        metadata = point.payload.get('metadata', {})
        if 'genre' in metadata:
            genres.update([g.strip() for g in metadata['genre'].split(',')])
        if 'year' in metadata:
            years.add(metadata['year'])
        if 'country' in metadata:
            countries.update([c.strip() for c in metadata['country'].split(',')])
        if 'director' in metadata:
            directors.add(metadata['director'])
    
    return {
        'genres': sorted([g for g in genres if g]),
        'years': sorted(years, reverse=True),
        'countries': sorted([c for c in countries if c]),
        'directors': sorted([d for d in directors if d])
    }

options = get_filter_options()

# Фильтры в колонках
col1, col2, col3, col4 = st.columns(4)

with col1:
    genre_filter = st.multiselect("genre", options['genres'])

with col2:
    year_filter = st.multiselect("year", options['years'])

with col3:
    country_filter = st.multiselect("country", options['countries'])

with col4:
    director_filter = st.multiselect("director", options['directors'])

# Количество результатов
k_results = st.slider("number of results", 1, 10, 5)

# Поиск при нажатии кнопки или вводе запроса
if st.button("Find movies") or query:
    
    # Собираем фильтры
    filter_conditions = []
    
    if genre_filter:
        filter_conditions.append(
            FieldCondition(
                key="metadata.genre",
                match=MatchAny(any=genre_filter)
            )
        )
    
    if year_filter:
        filter_conditions.append(
            FieldCondition(
                key="metadata.year", 
                match=MatchAny(any=year_filter)
            )
        )
    
    if country_filter:
        filter_conditions.append(
            FieldCondition(
                key="metadata.country",
                match=MatchAny(any=country_filter)
            )
        )
    
    if director_filter:
        filter_conditions.append(
            FieldCondition(
                key="metadata.director",
                match=MatchAny(any=director_filter)
            )
        )
    
    # Создаем фильтр если есть условия
    query_filter = Filter(must=filter_conditions) if filter_conditions else None
    
    # Векторизация запроса
    query_vector = model.encode(query).tolist() if query else None
    
    # Поиск в Qdrant
    results = client.query_points(
        collection_name="demo_collection",
        query=query_vector,
        query_filter=query_filter,
        limit=k_results
    )
    
    # Вывод результатов
    if results.points:
        # st.success(f" {len(results.points)} movies found")
        
        for i, result in enumerate(results.points):
            metadata = result.payload.get('metadata', {})
            
            with st.container():
                col_left, col_right = st.columns([1, 3])
                
                with col_right:
                    st.subheader(f"{metadata.get('title', 'unknown')}")
                    st.write(f"**year:** {metadata.get('year', 'unknown')} | "
                            f"**genre:** {metadata.get('genre', 'unknown')}")
                    st.write(f"**director:** {metadata.get('director', 'unknown')}")
                    st.write(f"**country:** {metadata.get('country', 'unknown')}")
                    st.write(f"**actors:** {metadata.get('actor', 'unknown')}")
                    st.write(f"**similarity:** {result.score:.3f}")
                    
                    description = result.payload.get('page_content', '')
                    if description:
                        with st.expander("description"):
                            st.write(description)
                    
                    if metadata.get('page_url'):
                        st.markdown(f"[Link to source]({metadata['page_url']})")
                
                st.markdown("---")
    else:
        st.warning("No movies found. Try changing your search or filters.")