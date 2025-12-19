import streamlit as st
from datetime import datetime
import nltk
from nltk.tokenize import word_tokenize
from nltk.corpus import stopwords
from nltk.stem import WordNetLemmatizer
import string
import requests
import json
from typing import List, Dict
import time
import random

# ==================== GOOGLE API CONFIGURATION ====================
MOBILE_API_KEY = 'AIzaSyBpxZwcTUF9NkHX8_7VlWLWOcpsObhWpbk'
SOCMED_API_KEY = 'AIzaSyD6UfC6ew9_BcmsIFlZ50xXHf9ozeRpcHY'

# Pilih API key yang akan digunakan
API_KEY = MOBILE_API_KEY  # Ganti dengan SOCMED_API_KEY jika ingin menggunakan yang lain
# ===============================================================

def ensure_nltk_data():
    """Download semua data NLTK yang diperlukan dengan error handling"""
    required = ["punkt", "wordnet", "omw-1.4", "stopwords", "punkt_tab"]
    
    for r in required:
        max_retries = 3
        for attempt in range(max_retries):
            try:
                nltk.data.find(r)
                print(f"✅ NLTK resource '{r}' already available")
                break
            except LookupError:
                print(f"⏳ Downloading NLTK resource '{r}' (attempt {attempt + 1}/{max_retries})...")
                try:
                    nltk.download(r, quiet=True)
                    print(f"✅ Successfully downloaded '{r}'")
                    time.sleep(1)
                    break
                except Exception as e:
                    print(f"❌ Error downloading '{r}': {str(e)}")
                    if attempt == max_retries - 1:
                        print(f"⚠️ Failed to download '{r}' after {max_retries} attempts")
                        if r == "punkt_tab":
                            print("⚠️ Using simple tokenizer as fallback for punkt_tab")
                    time.sleep(2)
            except Exception as e:
                print(f"⚠️ Unexpected error with '{r}': {str(e)}")
                break

def init_state():
    if "messages" not in st.session_state:
        st.session_state.messages = []
    if "backend" not in st.session_state:
        st.session_state.backend = "NLTK"
    if "use_simple_tokenizer" not in st.session_state:
        st.session_state.use_simple_tokenizer = False

def add_message(role: str, text: str):
    st.session_state.messages.append({"role": role, "text": text, "ts": datetime.utcnow().isoformat()})

def preprocess(text: str):
    """Preprocess text dengan fallback ke tokenizer sederhana jika NLTK gagal"""
    text = text.lower()
    
    try:
        tokens = word_tokenize(text)
    except LookupError as e:
        if "punkt_tab" in str(e):
            st.session_state.use_simple_tokenizer = True
            for punct in string.punctuation:
                text = text.replace(punct, f' {punct} ')
            tokens = text.split()
        else:
            raise e
    
    lemmatizer = WordNetLemmatizer()
    
    try:
        stops = set(stopwords.words("english"))
    except LookupError:
        stops = set()
        print("⚠️ Stopwords not available, using empty set")
    
    cleaned = []
    for t in tokens:
        if t.isalpha() and t not in stops:
            try:
                cleaned.append(lemmatizer.lemmatize(t))
            except:
                cleaned.append(t)
    
    return set(cleaned)

# ==================== DATABASE PANTAI INDONESIA ====================
BEACH_DATABASE = {
    "bali": [
        {"name": "Pantai Kuta", "location": "Bali", "rating": 4.5, "best_for": "Surfing, Sunset, Nightlife", 
         "description": "Pantai terkenal dengan ombak bagus untuk berselancar dan sunset spektakuler"},
        {"name": "Pantai Sanur", "location": "Bali", "rating": 4.4, "best_for": "Keluarga, Sunrise, Berenang",
         "description": "Pantai tenang dengan air jernih, cocok untuk berenang dan menikmati sunrise"},
        {"name": "Pantai Nusa Dua", "location": "Bali", "rating": 4.6, "best_for": "Mewah, Resort, Snorkeling",
         "description": "Pantai eksklusif dengan resort mewah dan air sangat jernih"},
        {"name": "Pantai Jimbaran", "location": "Bali", "rating": 4.3, "best_for": "Seafood, Romantic Dinner",
         "description": "Terkenal dengan seafood bakar di pinggir pantai saat sunset"},
        {"name": "Pantai Padang Padang", "location": "Bali", "rating": 4.2, "best_for": "Surfing, Photography",
         "description": "Pantai kecil di balik tebing, setting film Eat Pray Love"}
    ],
    "lombok": [
        {"name": "Pantai Senggigi", "location": "Lombok", "rating": 4.3, "best_for": "Sunset, Relaxing",
         "description": "Pantai dengan pasir putih dan pemandangan Gunung Agung di kejauhan"},
        {"name": "Pantai Kuta Lombok", "location": "Lombok", "rating": 4.5, "best_for": "Surfing, Secluded Beaches",
         "description": "Deretan pantai tersembunyi dengan ombak bagus untuk surfing"},
        {"name": "Pantai Pink", "location": "Lombok", "rating": 4.4, "best_for": "Photography, Unique",
         "description": "Pantai dengan pasir berwarna pink alami, sangat fotogenik"}
    ],
    "java": [
        {"name": "Pantai Anyer", "location": "Banten", "rating": 4.3, "best_for": "Weekend Getaway, Water Sports",
         "description": "Pantai terdekat dari Jakarta, cocok untuk liburan akhir pekan"},
        {"name": "Pantai Pangandaran", "location": "Jawa Barat", "rating": 4.2, "best_for": "Keluarga, Sunset",
         "description": "Pantai landai dengan sunset indah dan cagar alam"},
        {"name": "Pantai Parangtritis", "location": "Yogyakarta", "rating": 4.1, "best_for": "Sunset, Cultural",
         "description": "Pantai dengan ombak besar dan nilai mistis dalam budaya Jawa"},
        {"name": "Pantai Klayar", "location": "Jawa Timur", "rating": 4.4, "best_for": "Natural Pool, Photography",
         "description": "Pantai dengan kolam alami dan geyser air laut"}
    ],
    "sumatra": [
        {"name": "Pantai Lampuuk", "location": "Aceh", "rating": 4.6, "best_for": "White Sand, Crystal Water",
         "description": "Pantai dengan pasir putih halus dan air sebening kristal"},
        {"name": "Pantai Tanjung Tinggi", "location": "Belitung", "rating": 4.5, "best_for": "Granite Rocks, Photography",
         "description": "Pantai dengan batu granit besar, lokasi syuting Laskar Pelangi"},
        {"name": "Pantai Nongsa", "location": "Batam", "rating": 4.2, "best_for": "Weekend, Resort",
         "description": "Pantai dengan resort dan view Singapura di kejauhan"}
    ],
    "sulawesi": [
        {"name": "Pantai Losari", "location": "Makassar", "rating": 4.3, "best_for": "Sunset, Street Food",
         "description": "Pantai buatan terpanjang di dunia, terkenal dengan sunset dan makanan kaki lima"},
        {"name": "Pantai Tanjung Bira", "location": "Sulawesi Selatan", "rating": 4.7, "best_for": "White Sand, Diving",
         "description": "Pasir sehalus tepung dan air jernih untuk diving dan snorkeling"}
    ],
    "papua": [
        {"name": "Pantai Base G", "location": "Raja Ampat", "rating": 4.8, "best_for": "Diving, Paradise",
         "description": "Surga bagi penyelam dengan keanekaragaman hayati terbaik di dunia"}
    ]
}

# ==================== GOOGLE PLACES API ====================
def search_google_places(query: str, location: str = "Indonesia") -> List[Dict]:
    """Search for places using Google Places API"""
    try:
        url = "https://maps.googleapis.com/maps/api/place/textsearch/json"
        
        params = {
            "query": f"{query} {location} Indonesia",
            "key": API_KEY,
            "language": "id",
            "region": "id"
        }
        
        response = requests.get(url, params=params, timeout=10)
        
        if response.status_code == 200:
            data = response.json()
            
            if data.get("results"):
                places = []
                for result in data["results"][:5]:
                    place_info = {
                        "name": result.get("name", "Tidak diketahui"),
                        "address": result.get("formatted_address", "Alamat tidak tersedia"),
                        "rating": result.get("rating", "Tidak ada rating"),
                        "total_ratings": result.get("user_ratings_total", 0),
                        "open_now": result.get("opening_hours", {}).get("open_now", None),
                        "photo_reference": result.get("photos", [{}])[0].get("photo_reference") if result.get("photos") else None
                    }
                    places.append(place_info)
                return places
        return []
        
    except Exception as e:
        print(f"Error accessing Google API: {str(e)}")
        return []

def get_photo_url(photo_reference: str, max_width: int = 400) -> str:
    """Get photo URL from Google Places API"""
    if not photo_reference:
        return ""
    
    url = "https://maps.googleapis.com/maps/api/place/photo"
    params = {
        "maxwidth": max_width,
        "photoreference": photo_reference,
        "key": API_KEY
    }
    return f"{url}?maxwidth={max_width}&photoreference={photo_reference}&key={API_KEY}"

# ==================== RECOMMENDATION FUNCTIONS ====================
def get_top_beaches_indonesia() -> str:
    """Get top 5 beach recommendations across Indonesia"""
    try:
        all_beaches = []
        for region_beaches in BEACH_DATABASE.values():
            all_beaches.extend(region_beaches)
        
        # Sort by rating (highest first)
        sorted_beaches = sorted(all_beaches, key=lambda x: x['rating'], reverse=True)
        top_5 = sorted_beaches[:5]
        
        response = "🏆 **5 REKOMENDASI PANTAI TERBAIK DI INDONESIA:**\n\n"
        
        for i, beach in enumerate(top_5, 1):
            stars = "⭐" * int(beach['rating'])
            response += f"**{i}. {beach['name']}**\n"
            response += f"   📍 {beach['location']}\n"
            response += f"   ⭐ Rating: {beach['rating']} {stars}\n"
            response += f"   🎯 Cocok untuk: {beach['best_for']}\n"
            response += f"   📝 {beach['description']}\n\n"
        
        response += "**Tips Memilih Destinasi:**\n"
        response += "• 🏄 **Bali**: Untuk surfing, nightlife, dan resort mewah\n"
        response += "• 🏝️ **Lombok**: Untuk pantai sepi dan alam yang masih asli\n"
        response += "• 🌋 **Jawa**: Untuk akses mudah dari kota besar\n"
        response += "• 🤿 **Raja Ampat**: Untuk diving terbaik di dunia\n"
        response += "• ⛰️ **Belitung**: Untuk fotografi dengan batu granit\n\n"
        response += "💡 **Tanya spesifik seperti:** 'rekomendasi pantai di Bali' atau 'pantai untuk keluarga'"
        
        return response
        
    except Exception as e:
        return f"Maaf, terjadi kesalahan: {str(e)}"

def get_beaches_by_region(region: str) -> str:
    """Get beach recommendations for specific region"""
    region_lower = region.lower()
    
    # Map keywords to regions
    region_mapping = {
        "bali": "bali",
        "lombok": "lombok",
        "jawa": "java",
        "bandung": "java",
        "yogyakarta": "java",
        "jogja": "java",
        "sumatra": "sumatra",
        "aceh": "sumatra",
        "belitung": "sumatra",
        "sulawesi": "sulawesi",
        "makassar": "sulawesi",
        "papua": "papua",
        "raja ampat": "papua",
        "banten": "java",
        "anyer": "java"
    }
    
    # Find matching region
    matched_region = None
    for keyword, reg in region_mapping.items():
        if keyword in region_lower:
            matched_region = reg
            break
    
    if matched_region and matched_region in BEACH_DATABASE:
        beaches = BEACH_DATABASE[matched_region]
        
        # Try to get live data from Google API
        query = f"pantai {region}"
        live_places = search_google_places(query, region)
        
        response = f"🏝️ **REKOMENDASI PANTAI DI {region.upper()}:**\n\n"
        
        # Combine database and live data
        all_results = []
        
        # Add database beaches
        for beach in beaches[:3]:
            all_results.append({
                "type": "database",
                "data": beach
            })
        
        # Add live places from API
        if live_places:
            for place in live_places[:2]:
                all_results.append({
                    "type": "live",
                    "data": place
                })
        
        # Display results
        for i, result in enumerate(all_results[:5], 1):
            if result["type"] == "database":
                beach = result["data"]
                stars = "⭐" * int(beach['rating'])
                response += f"**{i}. {beach['name']}**\n"
                response += f"   📍 {beach['location']}\n"
                response += f"   ⭐ Rating: {beach['rating']} {stars}\n"
                response += f"   🎯 {beach['best_for']}\n"
                response += f"   📝 {beach['description']}\n\n"
            else:
                place = result["data"]
                response += f"**{i}. {place['name']}**\n"
                response += f"   📍 {place['address']}\n"
                if place['rating'] != "Tidak ada rating":
                    stars = "⭐" * int(float(place['rating']))
                    response += f"   ⭐ Rating: {place['rating']} {stars}\n"
                if place['total_ratings'] > 0:
                    response += f"   👥 {place['total_ratings']} ulasan\n"
                if place['open_now'] is not None:
                    status = "🟢 Buka" if place['open_now'] else "🔴 Tutup"
                    response += f"   {status}\n"
                response += "\n"
        
        # Add region-specific tips
        tips = {
            "bali": "\n**Tips Bali:**\n• Musim terbaik: April-September\n• Sewa motor untuk mobilitas\n• Coba babi guling dan lawar\n",
            "lombok": "\n**Tips Lombok:**\n• Kunjungi Gili Trawangan\n• Coba ayam taliwang\n• Sewa boat untuk island hopping\n",
            "java": "\n**Tips Jawa:**\n• Mudah diakses dari kota besar\n• Coba seafood segar\n• Bawa sunscreen\n",
            "sumatra": "\n**Tips Sumatra:**\n• Coba mie aceh\n• Kunjungi Danau Toba\n• Bawa jas hujan (hujan tropis)\n",
            "sulawesi": "\n**Tips Sulawesi:**\n• Coba coto makassar\n• Kunjungi Tana Toraja\n• Perfect for diving\n",
            "papua": "\n**Tips Papua:**\n• Butuh perencanaan khusus\n• Season terbaik: Oktober-April\n• Surga diving dunia\n"
        }
        
        if matched_region in tips:
            response += tips[matched_region]
        
        return response
    
    # If region not found, return general recommendations
    return get_top_beaches_indonesia()

def get_beaches_by_category(category: str) -> str:
    """Get beaches based on activity/category"""
    category_lower = category.lower()
    
    category_mapping = {
        "surfing": ["Pantai Kuta", "Pantai Kuta Lombok", "Pantai Padang Padang"],
        "keluarga": ["Pantai Sanur", "Pantai Pangandaran", "Pantai Nusa Dua"],
        "romantis": ["Pantai Jimbaran", "Pantai Pink", "Pantai Tanjung Bira"],
        "mewah": ["Pantai Nusa Dua", "Pantai Nongsa", "Marbella Anyer"],
        "foto": ["Pantai Pink", "Pantai Tanjung Tinggi", "Pantai Klayar"],
        "diving": ["Pantai Base G", "Pantai Tanjung Bira", "Pantai Nusa Dua"],
        "sepi": ["Pantai Kuta Lombok", "Pantai Lampuuk", "Pantai Klayar"]
    }
    
    for cat_key, beaches in category_mapping.items():
        if cat_key in category_lower:
            response = f"🏝️ **REKOMENDASI PANTAI UNTUK {category.upper()}:**\n\n"
            
            for i, beach_name in enumerate(beaches[:5], 1):
                # Find beach in database
                for region_beaches in BEACH_DATABASE.values():
                    for beach in region_beaches:
                        if beach["name"] == beach_name:
                            stars = "⭐" * int(beach['rating'])
                            response += f"**{i}. {beach['name']}**\n"
                            response += f"   📍 {beach['location']}\n"
                            response += f"   ⭐ Rating: {beach['rating']} {stars}\n"
                            response += f"   🎯 {beach['best_for']}\n"
                            response += f"   📝 {beach['description']}\n\n"
                            break
            
            response += f"**Kenapa cocok untuk {category}:**\n"
            if cat_key == "surfing":
                response += "• Ombak konsisten dan bagus\n• Banyak sekolah surfing\n• Sewa papan mudah\n"
            elif cat_key == "keluarga":
                response += "• Air tenang dan aman\n• Fasilitas lengkap\n• Banyak aktivitas anak\n"
            elif cat_key == "romantis":
                response += "• Sunset indah\n• Restoran romantis\n• Suasana private\n"
            
            return response
    
    return get_top_beaches_indonesia()

# ==================== UPDATED INTENTS ====================
INTENTS = [
    {"patterns": ["hi", "hello", "halo", "hai"], "reply": "Halo! Ada yang bisa saya bantu?"},
    {"patterns": ["nama", "siapa nama kamu", "who are you"], "reply": "Saya Chatbot spesialis rekomendasi pantai Indonesia! 🏖️"},
    {"patterns": ["cuaca", "weather"], "reply": "Saya tidak punya akses cuaca real-time, tapi pantai Indonesia umumnya cerah! ☀️"},
    {"patterns": ["terima kasih", "thanks", "thank you"], "reply": "Sama-sama! Selamat berlibur! 🏝️"},
    {"patterns": ["help", "bantuan", "cara pakai"], "reply": "Tanya saya tentang: rekomendasi pantai, pantai di [daerah], atau pantai untuk [aktivitas]!"},
    {"patterns": ["rekomendasi", "recommend", "terbaik", "top"], "reply": "get_top_beaches"},
    {"patterns": ["pantai", "beach", "wisata", "liburan"], "reply": "get_general_beach_info"},
]

def match_intent(user_text: str):
    user_set = preprocess(user_text)
    best_score = 0.0
    best_reply = None
    
    # Check for specific patterns first
    user_lower = user_text.lower()
    
    # Check for region queries
    regions = ["bali", "lombok", "jawa", "sumatra", "sulawesi", "papua", 
               "bandung", "yogyakarta", "jogja", "aceh", "belitung", "makassar",
               "anyer", "banten", "raja ampat"]
    
    for region in regions:
        if region in user_lower:
            return f"get_beaches_region:{region}"
    
    # Check for category queries
    categories = ["surfing", "selancar", "keluarga", "romantis", "mewah", 
                  "foto", "fotografi", "diving", "selam", "sepi", "tenang"]
    
    for category in categories:
        if category in user_lower:
            return f"get_beaches_category:{category}"
    
    # Check for general beach keywords
    beach_keywords = {"pantai", "beach", "rekomendasi", "wisata", "liburan", "laut"}
    if beach_keywords.intersection(user_set):
        return "get_top_beaches"
    
    # Check intent patterns
    for intent in INTENTS:
        for pat in intent["patterns"]:
            pat_set = preprocess(pat)
            if not pat_set:
                continue
            inter = user_set.intersection(pat_set)
            union = user_set.union(pat_set)
            score = len(inter) / (len(union) if union else 1)
            if score > best_score:
                best_score = score
                best_reply = intent["reply"]
    
    if best_score >= 0.25:
        return best_reply
    return None

def rule_based_reply(user_text: str) -> str:
    matched = match_intent(user_text)
    
    if matched:
        if matched == "get_top_beaches":
            return get_top_beaches_indonesia()
        elif matched.startswith("get_beaches_region:"):
            region = matched.split(":")[1]
            return get_beaches_by_region(region)
        elif matched.startswith("get_beaches_category:"):
            category = matched.split(":")[1]
            return get_beaches_by_category(category)
        elif matched == "get_general_beach_info":
            return """🏖️ **REKOMENDASI PANTAI INDONESIA**
            
Saya bisa membantu Anda menemukan pantai terbaik di Indonesia! Coba tanyakan:
            
**📌 Berdasarkan daerah:**
• "Rekomendasi pantai di Bali"
• "Pantai terbaik di Lombok"
• "Wisata pantai Jawa Barat"
• "Pantai di Sumatra"
            
**🎯 Berdasarkan aktivitas:**
• "Pantai untuk surfing"
• "Pantai cocok untuk keluarga"
• "Pantai romantis untuk couple"
• "Pantai dengan pemandangan foto terbaik"
            
**🏆 Top 5 Indonesia:**
• "Rekomendasi pantai terbaik Indonesia"
• "5 pantai wajib dikunjungi"
            
Mau cari yang mana?"""
        else:
            return matched
    
    # Fallback for general beach queries
    user_lower = user_text.lower()
    if any(word in user_lower for word in ["pantai", "beach", "laut", "pasir"]):
        return get_top_beaches_indonesia()
    
    return "Maaf, saya belum paham. Coba tanya tentang rekomendasi pantai di Indonesia! 🏝️"

# ==================== UI FUNCTIONS ====================
def render_chat():
    for msg in st.session_state.messages:
        if msg["role"] == "user":
            st.markdown(
                f"<div style='display:flex;justify-content:flex-end;margin:6px'>"
                f"<div style='background:#0b93f6;color:white;padding:10px;border-radius:12px;max-width:80%'>"
                f"{msg['text']}</div></div>",
                unsafe_allow_html=True,
            )
        else:
            # Untuk respons panjang (rekomendasi pantai), gunakan container khusus
            if any(emoji in msg['text'] for emoji in ["🏖️", "🏝️", "🏆"]):
                with st.container():
                    st.markdown(msg['text'])
            else:
                st.markdown(
                    f"<div style='display:flex;justify-content:flex-start;margin:6px'>"
                    f"<div style='background:#f1f0f0;color:#111;padding:10px;border-radius:12px;max-width:80%'>"
                    f"{msg['text']}</div></div>",
                    unsafe_allow_html=True,
                )

def main():
    # Jalankan ensure_nltk_data di awal dengan progress indicator
    with st.spinner("Menyiapkan sistem..."):
        ensure_nltk_data()
    
    init_state()
    st.set_page_config(page_title="Chatbot Rekomendasi Pantai", page_icon="🏖️", layout="centered")

    st.title("🏖️ Chatbot Rekomendasi Pantai Indonesia")
    st.write("Spesialis rekomendasi pantai terbaik di seluruh Indonesia • Powered by Google API")
    
    # Tampilkan status tokenizer
    if st.session_state.get("use_simple_tokenizer", False):
        st.warning("⚠️ Menggunakan tokenizer sederhana")
    
    # Quick action buttons
    st.subheader("🚀 Coba Pertanyaan Cepat:")
    col1, col2, col3, col4 = st.columns(4)
    
    with col1:
        if st.button("🏆 Top 5 Indonesia"):
            st.session_state.user_input = "Rekomendasi pantai terbaik Indonesia"
            st.rerun()
    
    with col2:
        if st.button("🏝️ Bali"):
            st.session_state.user_input = "Pantai di Bali"
            st.rerun()
    
    with col3:
        if st.button("🏄 Surfing"):
            st.session_state.user_input = "Pantai untuk surfing"
            st.rerun()
    
    with col4:
        if st.button("👨‍👩‍👧‍👦 Keluarga"):
            st.session_state.user_input = "Pantai cocok untuk keluarga"
            st.rerun()
    
    with st.sidebar:
        st.header("⚙️ Pengaturan & Info")
        st.info(f"🌐 API Status: {'🟢 Aktif' if API_KEY else '🔴 Tidak aktif'}")
        
        # Tampilkan status NLTK
        if st.session_state.get("use_simple_tokenizer", False):
            st.warning("Tokenizer: Sederhana")
        else:
            st.success("Tokenizer: NLTK Full")
        
        st.markdown("### 📍 Daerah Tersedia:")
        st.code("""
• Bali
• Lombok
• Jawa (Anyer, Pangandaran)
• Sumatra (Aceh, Belitung)
• Sulawesi (Makassar)
• Papua (Raja Ampat)
        """)
        
        st.markdown("### 🎯 Kategori:")
        st.code("""
• Surfing/Selancar
• Keluarga
• Romantis
• Mewah
• Fotografi
• Diving/Selam
• Sepi/Tenang
        """)
        
        backend = st.selectbox("Backend", ["NLTK + Database", "Google API"], index=0)
        st.session_state.backend = backend
        
        if st.button("🧹 Bersihkan Percakapan"):
            st.session_state.messages = []
            st.rerun()
        
        # Tombol untuk download NLTK data manual
        if st.button("🔄 Download NLTK Data"):
            with st.spinner("Downloading..."):
                ensure_nltk_data()
            st.success("Download selesai!")
            st.rerun()

    chat_box = st.container()
    with chat_box:
        render_chat()

    # Input area
    col_input, col_send = st.columns([5, 1])
    with col_input:
        user_input = st.text_input(
            "Tanya tentang pantai di Indonesia...",
            key="user_input",
            placeholder="Contoh: rekomendasi pantai di Bali untuk surfing"
        )
    
    with col_send:
        send = st.button("Kirim ✨", type="primary", use_container_width=True)

    if send and user_input.strip():
        add_message("user", user_input)
        with st.spinner("Mencari rekomendasi terbaik..."):
            reply = rule_based_reply(user_input)
            add_message("assistant", reply)
        st.rerun()

if __name__ == "__main__":
    main()