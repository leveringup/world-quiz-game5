import streamlit as st
import json
import random
import folium
from streamlit_folium import st_folium
from shapely.geometry import shape, Point
import base64
import os
import time

# --- 1. การตั้งค่าหน้าเว็บและ CSS ---
st.set_page_config(page_title="Chicken Hunter 2026 🍗", layout="wide")

st.markdown("""
    <style>
    @import url('https://fonts.googleapis.com/css2?family=Kanit:wght@300;400;500;600;700&display=swap');
    html, body, [class*="css"] { font-family: 'Kanit', sans-serif; background-color: #F8F9FD; }
    .block-container { padding-top: 0rem !important; } 
    .main-panel { background: white; border-radius: 20px; padding: 20px; box-shadow: 0 8px 32px rgba(0,0,0,0.05); }
    .stButton > button { border-radius: 12px; font-weight: 600; height: 3em; width: 100%; background: #4C6EF5; color: white; border:none; }
    .direction-box { background: #fff3bf; padding: 10px; border-radius: 10px; border-left: 5px solid #fab005; margin-top: 10px; font-weight: bold; }
    .win-overlay { background: #7ED957; padding: 20px; border-radius: 15px; text-align: center; color: white; border: 4px solid white; margin-bottom: 15px; }
    .boss-overlay { background: #e67e22; padding: 20px; border-radius: 15px; text-align: center; color: white; border: 4px solid white; margin-bottom: 15px; }
    
    .score-card {
        background: #F1F3F5; 
        padding: 15px; 
        border-radius: 18px; 
        text-align: center; 
        border: 2px solid #E9ECEF;
        display: flex;
        flex-direction: column;
        justify-content: center;
        align-items: center;
        height: 100%; 
    }
    </style>
    """, unsafe_allow_html=True)

# --- 2. ฟังก์ชันระบบเสียง (ห้ามตัดจนกว่าจะคลิกใหม่) ---
if 'audio_html' not in st.session_state: st.session_state.audio_html = ""

def play_sound(category):
    folder = f"sounds_{category}"
    if os.path.exists(folder):
        files = [f for f in os.listdir(folder) if f.endswith(('.mp3', '.cho', '.wav', '.m4a'))]
        if files:
            random.shuffle(files)
            chosen = files[0]
            with open(os.path.join(folder, chosen), "rb") as f:
                b64 = base64.b64encode(f.read()).decode()
                audio_id = f"audio_{random.randint(1000, 9999)}"
                st.session_state.audio_html = f"""
                    <div id="{audio_id}_container" style="display:none;">
                        <audio autoplay id="{audio_id}">
                            <source src="data:audio/mp3;base64,{b64}" type="audio/mp3">
                        </audio>
                    </div>
                """

def get_direction(lat1, lon1, lat2, lon2):
    dy, dx = lat2 - lat1, lon2 - lon1
    if abs(dy) > abs(dx): return "☝️ อยู่ทางทิศเหนือคร้าบ" if dy > 0 else "👇 อยู่ทางทิศใต้จั้บ"
    return "👉 อยู่ทางทิศตะวันออกงับ" if dx > 0 else "👈 อยู่ทางทิศตะวันตกน้า"

# --- 3. โหลดข้อมูล ---
@st.cache_data
def load_game_data():
    try:
        with open('world_data.json', 'r', encoding='utf-8') as f: q1 = json.load(f)
        with open('world_data2.json', 'r', encoding='utf-8') as f: q2 = json.load(f)
        with open('countries.geojson', 'r', encoding='utf-8') as f: geo = json.load(f)
        return q1, q2, geo
    except: return [], [], {"type": "FeatureCollection", "features": []}

all_quizzes, boss_quizzes, countries_geojson = load_game_data()

# --- 4. ตัวแปรด่านและรูปสัตว์ ---
STAGES = ["South America", "Oceania", "North America", "Europe", "Asia", "Africa", "THE WORLD BOSS"]
TH_STAGES = ["อเมริกาใต้", "โอเชียเนีย", "อเมริกาเหนือ", "ยุโรป", "เอเชีย", "แอฟริกา", "บอสโลก!"]
CENTERS = [[-15, -60], [-25, 133], [40, -100], [50, 15], [30, 100], [0, 20], [20, 0]]

CHAR_URLS = [
    'https://png.pngtree.com/png-clipart/20240621/original/pngtree-shiba-inu-meme-sticker-illustration-png-image_15377653.png', 
    'https://png.pngtree.com/png-clipart/20241007/original/pngtree-funny-cat-meme-illustration-png-image_16224491.png', 
    'https://png.pngtree.com/png-clipart/20240709/original/pngtree-cute-cat-meme-sticker-illustration-png-image_15523319.png', 
    'https://png.pngtree.com/recommend-works/png-clipart/20240528/ourmid/pngtree-hardworking-cat-meme-sticker-tshirt-illustration-png-image_12505363.png', 
    'https://stickershop.line-scdn.net/stickershop/v1/product/3862056/LINEStorePC/main.png?v=1', 
    'https://i.pinimg.com/236x/d1/36/0e/d1360e21264dc2f01343de36063bfd83.jpg',
    'https://png.pngtree.com/png-vector/20241204/ourmid/pngtree-watermelon-dog-meme-sticker-t-shirt-vector-cute-illustration-png-image_14579768.png'
]

# --- 5. Session State ---
if 'idx' not in st.session_state: st.session_state.idx = 0
if 'mastered' not in st.session_state: st.session_state.mastered = []
if 'score' not in st.session_state: st.session_state.score = 0
if 'chicken_count' not in st.session_state: st.session_state.chicken_count = 0
if 'quiz' not in st.session_state: st.session_state.quiz = None
if 'player_pos' not in st.session_state: st.session_state.player_pos = CENTERS[0]
if 'feedback' not in st.session_state: st.session_state.feedback = "🎯 เริ่มด่านแรกกันเลย!"
if 'show_win' not in st.session_state: st.session_state.show_win = False
if 'dir_hint' not in st.session_state: st.session_state.dir_hint = ""
if 'last_hit' not in st.session_state: st.session_state.last_hit = None

def set_quiz():
    curr = STAGES[st.session_state.idx]
    pool = boss_quizzes if curr == "THE WORLD BOSS" else [q for q in all_quizzes if q.get('continent') == curr]
    avail = [q for q in pool if q['country'] not in st.session_state.mastered]
    if not avail: st.session_state.show_win = True
    else: st.session_state.quiz = random.choice(avail)

if st.session_state.quiz is None: set_quiz()

# --- 6. Interface (UI) ---
col_info, col_map = st.columns([1, 2.5])

with col_info:
    st.components.v1.html(st.session_state.audio_html, height=0)
    
    st.markdown('<div class="main-panel">', unsafe_allow_html=True)
    st.title("🍗 ภารกิจสะสมแต้มบุญ & น่องไก่")
    
    if st.session_state.idx == 6 and st.session_state.show_win:
        st.markdown(f'<div class="boss-overlay"><h2 style="margin:0;">🏆 YOU WIN!</h2><p>ยินดีด้วยคุณได้กินไก่เพิ่มเป็นตัวที่ <b>{st.session_state.chicken_count + 1}</b>!</p><h3 style="margin:0;">💰 คะแนนสะสมรวม: {st.session_state.score} คะแนน</h3></div>', unsafe_allow_html=True)
        st.image('https://png.pngtree.com/thumb_back/fh260/background/20210908/pngtree-spicy-and-delicious-fried-chicken-indoor-posing-photo-with-pictures-image_822938.jpg', use_container_width=True)
        if st.button("🍗 อยากกินไก่เพิ่มโปรดคลิ๊ก"):
            st.session_state.chicken_count += 1; st.session_state.idx = 0; st.session_state.mastered = []
            st.session_state.show_win = False; st.session_state.quiz = None; st.session_state.player_pos = CENTERS[0]
            st.session_state.feedback = "🎯 ยินดีต้อนรับ! เริ่มลุยทวีปแรกกันเลย"
            st.session_state.audio_html = ""; st.rerun()

    elif st.session_state.show_win:
        st.markdown(f'<div class="win-overlay"><h2 style="margin:0;">🎉 LEVEL UP!</h2><p>ปลดล็อกด่าน {TH_STAGES[st.session_state.idx+1]} แล้วจ้า</p><h3 style="margin:0;">🚀 ไปปกันต่ออออ</h3></div>', unsafe_allow_html=True)
        st.image(CHAR_URLS[st.session_state.idx], width=150)
        if st.button("⏭️ ไปด่านต่อไป "):
            st.session_state.idx += 1; st.session_state.mastered = []; st.session_state.show_win = False
            st.session_state.player_pos = CENTERS[st.session_state.idx]; st.session_state.quiz = None
            st.session_state.feedback = f"✨ ยินดีต้อนรับสู่ทวีป {TH_STAGES[st.session_state.idx]}!"
            st.session_state.audio_html = ""; st.rerun()

    else:
        st.write(f"📍 ทวีป: {TH_STAGES[st.session_state.idx]}")
        curr_cont = STAGES[st.session_state.idx]
        pool = boss_quizzes if curr_cont == "THE WORLD BOSS" else [q for q in all_quizzes if q.get('continent') == curr_cont]
        st.write(f"📊 ภารกิจ: {len(st.session_state.mastered)} / {len(pool)} | 🍗 กินไก่ไป {st.session_state.chicken_count} ...")
        st.progress(len(st.session_state.mastered)/len(pool) if len(pool)>0 else 0)
        c1, c2 = st.columns([1, 1.2])
        with c1: st.image(CHAR_URLS[st.session_state.idx], width=120)
        with c2: st.markdown(f'<div class="score-card"><p style="margin:0; font-size: 0.85rem; color: #666; font-weight: 600;">💰 SCORE</p><p style="margin:0; font-size: 1.8rem; font-weight: 800; color: #4C6EF5;">{st.session_state.score}</p></div>', unsafe_allow_html=True)
        st.info(f"💡 คำใบ้: {st.session_state.quiz['hint']}")
        if st.session_state.dir_hint: st.markdown(f'<div class="direction-box">🧭 คำแนะนำ: {st.session_state.dir_hint}</div>', unsafe_allow_html=True)
        st.warning(st.session_state.feedback)
        if st.button("⏭️ ข้ามข้อนี้"): st.session_state.dir_hint = ""; set_quiz(); st.rerun()
    st.markdown('</div>', unsafe_allow_html=True)

# --- 7. แผนที่ ---
with col_map:
    m = folium.Map(location=st.session_state.player_pos, zoom_start=3, tiles="cartodbpositron", zoom_control=False)
    def style_fn(feature):
        f_cont = feature['properties'].get('continent') or feature['properties'].get('CONTINENT')
        curr_cont = STAGES[st.session_state.idx]
        if curr_cont == "THE WORLD BOSS": return {'fillColor': '#9b59b6', 'color': 'white', 'fillOpacity': 0.1, 'weight': 1}
        if f_cont == curr_cont: return {'fillColor': '#9b59b6', 'color': '#8e44ad', 'fillOpacity': 0.3, 'weight': 2}
        return {'fillColor': '#dee2e6', 'color': 'white', 'fillOpacity': 0.1, 'weight': 1}

    folium.GeoJson(countries_geojson, style_function=style_fn).add_to(m)
    if st.session_state.last_hit:
        folium.GeoJson(st.session_state.last_hit['feat'], style_function=lambda x: {'fillColor': st.session_state.last_hit['color'], 'color': st.session_state.last_hit['color'], 'fillOpacity': 0.6, 'weight': 3}).add_to(m)
    folium.Marker(st.session_state.player_pos, icon=folium.CustomIcon(CHAR_URLS[st.session_state.idx], icon_size=(70, 70))).add_to(m)
    
    res = st_folium(m, width="100%", height=750, key="hunter_final_stable_v3")

    if res and res.get("last_clicked") and not st.session_state.show_win:
        lat, lon = res["last_clicked"]["lat"], res["last_clicked"]["lng"]
        if [lat, lon] != st.session_state.player_pos:
            st.session_state.player_pos = [lat, lon]
            st.session_state.audio_html = "" 
            p = Point(lon, lat); target = None
            for feat in countries_geojson['features']:
                if shape(feat['geometry']).contains(p): target = feat; break
            
            if target:
                props = target['properties']
                clicked_cont = props.get('continent') or props.get('CONTINENT')
                target_cont = STAGES[st.session_state.idx]
                if target_cont != "THE WORLD BOSS" and clicked_cont != target_cont:
                    st.session_state.feedback = f"⚠️ ต้องเล่นทวีป {TH_STAGES[st.session_state.idx]} ให้ครบก่อน!"
                    st.session_state.last_hit = {"feat": target, "color": "orange"}
                    play_sound("wrong")
                else:
                    ans = st.session_state.quiz['country'].lower()
                    real = (props.get('name') or props.get('name_long') or "").lower()
                    if ans in real or real in ans:
                        st.session_state.score += (50 if target_cont == "THE WORLD BOSS" else 10)
                        st.session_state.mastered.append(st.session_state.quiz['country'])
                        st.session_state.feedback = f"✅ ถูกต้อง! นี่คือ {props.get('name')}"
                        st.session_state.last_hit = {"feat": target, "color": "green"}
                        st.session_state.dir_hint = ""; play_sound("correct")
                        set_quiz()
                    else:
                        st.session_state.feedback = f"❌ ผิด! นั่นคือ {props.get('name')}"
                        st.session_state.last_hit = {"feat": target, "color": "red"}
                        st.session_state.dir_hint = get_direction(lat, lon, st.session_state.quiz['lat'], st.session_state.quiz['lon'])
                        play_sound("wrong")
            else:
                st.session_state.feedback = "🌊 ยินดีด้วยคุณได้เป็นนางเงือกแล้ว! โปรดคลิกให้โดนประเทศเพื่อกลับไปเป็นคนจ้า"
                st.session_state.last_hit = None; play_sound("wrong")
            
            time.sleep(0.1); st.rerun()