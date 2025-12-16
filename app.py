import streamlit as st
import base64
import time
from streamlit_autorefresh import st_autorefresh

# --- SAYFA AYARLARI ---
st.set_page_config(page_title="101 - Online", page_icon="💣", layout="centered")

# --- GLOBAL HAFIZA (ORTAK BEYİN) ---
# Bu kısım sayesinde veriler herkes için ortak olur.
@st.cache_resource
class GameState:
    def __init__(self):
        self.active = False
        self.players = []     # [{'name': 'Oğuz', 'number': 55, 'status': 'active'}, ...]
        self.clicked = set()  # {1, 2, 55, 99...}
        self.max_num = 101
        self.turn_index = 0
        self.game_over = False
        self.loser = ""
        self.boom_trigger = False # Ses çalma tetikleyicisi
        self.logs = [] # Olay günlüğü (Kim ne yaptı)

    def reset(self):
        self.__init__()

# Sunucu her yeniden başladığında hafıza silinmesin diye cache kullanıyoruz
if "store" not in st.session_state:
    st.session_state.store = GameState()

store = st.session_state.store

# --- OTOMATİK YENİLEME ---
# Herkesin ekranı 2 saniyede bir güncellensin ki Fati oynayınca Oğuz görsün.
st_autorefresh(interval=2000, key="game_sync")

# --- CSS TEMA (WHATSAPP) ---
st.markdown("""
    <style>
    .stApp { background-color: #ECE5DD; }
    h1, h2, h3 { color: #075E54; font-family: 'Helvetica', sans-serif; text-align: center; }
    
    div.stButton > button {
        background-color: #FFFFFF; color: #4a4a4a; border-radius: 10px;
        border: none; border-bottom: 2px solid #d1d1d1; font-weight: bold;
        width: 100%; height: 50px;
    }
    div.stButton > button:hover { background-color: #f0f0f0; color: #075E54; }
    
    .player-card {
        background-color: white; padding: 10px; border-radius: 10px;
        box-shadow: 0 2px 5px rgba(0,0,0,0.1); text-align: center;
        margin-bottom: 5px; font-weight: bold; color: #121212;
    }
    .active-turn { border: 3px solid #128C7E; background-color: #DCF8C6; transform: scale(1.05); }
    .eliminated { background-color: #ffcccc; border: 2px solid #FF3B30; text-decoration: line-through; opacity: 0.7; }
    
    .log-box { font-size: 12px; color: #555; font-style: italic; text-align: center; margin-bottom: 10px;}
    </style>
""", unsafe_allow_html=True)

# --- SES ÇALMA ---
def play_sound():
    # Sadece tetiklendiğinde çalışır
    try:
        with open("patlama.wav", "rb") as f:
            data = f.read()
            b64 = base64.b64encode(data).decode()
            md = f"""
                <audio autoplay="true">
                <source src="data:audio/wav;base64,{b64}" type="audio/wav">
                </audio>
                """
            st.markdown(md, unsafe_allow_html=True)
    except:
        pass

# --- OYUN FONKSİYONLARI ---
def setup_game(names, numbers, max_n):
    store.reset()
    chosen = set()
    
    for i in range(len(names)):
        p_name = names[i].strip()
        p_num_str = numbers[i].strip()
        
        if not p_name or not p_num_str:
            st.error("İsim veya sayı boş olamaz.")
            return
        
        try:
            val = int(p_num_str)
        except:
            st.error(f"{p_name} geçersiz sayı girdi.")
            return
            
        if not (1 <= val <= max_n):
            st.error(f"{val} sayısı 1-{max_n} arasında değil.")
            return
        
        if val in chosen:
            st.error(f"{val} sayısı çakışıyor! Başkası seçmiş.")
            return
        
        chosen.add(val)
        store.players.append({'name': p_name, 'number': val, 'status': 'active'})
    
    store.max_num = max_n
    store.active = True
    store.logs.append("Oyun Başladı!")

def make_move(number, player_name):
    # Sıra kontrolü (Eğer sıra sende değilse basamazsın)
    current_player = store.players[store.turn_index]
    
    # Basılan numara kaydedilir
    store.clicked.add(number)
    
    # Patlama kontrolü
    hit_index = None
    for i, p in enumerate(store.players):
        if p['number'] == number and p['status'] == 'active':
            hit_index = i
            break
            
    if hit_index is not None:
        # BOOM
        victim = store.players[hit_index]['name']
        store.players[hit_index]['status'] = 'eliminated'
        store.logs.append(f"💣 {player_name}, {victim}'i patlattı!")
        
        # Sona kalan kontrolü
        active_p = [p for p in store.players if p['status'] == 'active']
        if len(active_p) == 1:
            store.game_over = True
            store.loser = active_p[0]['name']
            store.boom_trigger = True # Ses çal
            store.logs.append(f"🏁 OYUN BİTTİ! Kaybeden: {store.loser}")
    else:
        # Temiz
        # store.logs.append(f"✅ {player_name}: {number} temiz.") # Log kirliliği yapmasın diye kapalı
        pass

    # Sırayı değiştir
    # Aktif oyuncu bulana kadar indexi artır
    alive_count = sum(1 for p in store.players if p['status'] == 'active')
    if alive_count > 1:
        next_idx = (store.turn_index + 1) % len(store.players)
        while store.players[next_idx]['status'] != 'active':
            next_idx = (next_idx + 1) % len(store.players)
        store.turn_index = next_idx

# --- ANA EKRAN MANTIĞI ---

if not store.active:
    # --- KURULUM EKRANI (LOBİ) ---
    st.title("🛠️ 101 Kurulum")
    st.info("Oyunu sadece 1 kişi (Admin) kurup başlatsın. Diğerleri beklesin.")
    
    col1, col2 = st.columns(2)
    p_count = col1.number_input("Oyuncu Sayısı", 2, 12, 4)
    max_val = col2.number_input("Bitiş Sayısı", 10, 200, 101)
    
    names = []
    nums = []
    
    for i in range(p_count):
        c1, c2 = st.columns([2,1])
        names.append(c1.text_input(f"İsim {i+1}", value=f"Oyuncu {i+1}", key=f"n{i}"))
        nums.append(c2.text_input(f"Sayı {i+1}", type="password", key=f"nm{i}"))
        
    if st.button("OYUNU BAŞLAT", use_container_width=True):
        setup_game(names, nums, max_val)
        st.rerun()

else:
    # --- OYUN EKRANI (HERKES BURAYI GÖRÜR) ---
    
    # 1. Ses Kontrolü
    if store.boom_trigger:
        play_sound()
        # Ses sürekli çalmasın diye trigger'ı hemen kapatmıyoruz, 
        # çünkü diğer oyuncuların ekranına da gitmesi lazım.
        # Bu basit yapıda ses biraz tekrarlayabilir, idare ederiz :)
        time.sleep(1) 
        store.boom_trigger = False

    # 2. Oyun Bitti mi?
    if store.game_over:
        st.balloons()
        st.error(f"💀 KAYBEDEN: {store.loser}")
        st.info("Hesaplar ona ait!")
        
        if st.button("LOBİYE DÖN (Reset)", use_container_width=True):
            store.reset()
            st.rerun()
            
    else:
        # 3. KİMLİK SEÇİMİ (BEN KİMİM?)
        # Kullanıcının kim olduğunu tarayıcıda tutmak zorundayız.
        # Basitçe bir selectbox koyalım.
        
        st.title("💣 101 Online")
        
        # Kenar çubuğunda kimlik seçimi
        player_names = [p['name'] for p in store.players]
        my_identity = st.selectbox("ÖNCE KENDİNİ SEÇ:", ["İzleyici"] + player_names)
        
        current_player_name = store.players[store.turn_index]['name']
        
        # Sıra Bilgisi
        if my_identity == current_player_name:
            st.success(f"SIRA SENDE, {my_identity.upper()}! BİR SAYI SEÇ.")
        else:
            st.warning(f"SIRA ŞU AN: {current_player_name}")

        # 4. OYUNCU KARTLARI (GRID)
        cols = st.columns(4)
        for i, p in enumerate(store.players):
            css = "player-card"
            stat = "Çevrimiçi"
            if p['status'] == 'eliminated':
                css += " eliminated"
                stat = "ELENDİ"
            elif i == store.turn_index:
                css += " active-turn"
                stat = "YAZIYOR..."
                
            with cols[i % 4]:
                st.markdown(f"""
                <div class="{css}">
                    <div>{p['name']}</div>
                    <small>{stat}</small>
                </div>
                """, unsafe_allow_html=True)

        # Log (Olaylar)
        if store.logs:
            st.markdown(f"<div class='log-box'>Son Olay: {store.logs[-1]}</div>", unsafe_allow_html=True)
        
        st.divider()

        # 5. SAYI TABLOSU
        grid_cols = 5
        btn_cols = st.columns(grid_cols)
        
        for i in range(1, store.max_num + 1):
            c_idx = (i-1) % grid_cols
            col = btn_cols[c_idx]
            
            # Buton durumu
            if i in store.clicked:
                # Tıklanmışsa, kimin sayısıydı?
                owner = None
                for p in store.players:
                    if p['number'] == i:
                        owner = p
                        break
                
                if owner:
                    col.error("💥") # Patlak
                else:
                    col.empty() # Boşluk (Güvenli)
            else:
                # Tıklanmamış Buton
                # Sadece sıra bendeyse ve ben bir oyuncuysam tıklayabilirim
                is_my_turn = (my_identity == current_player_name)
                
                # Butona basılınca:
                if col.button(str(i), key=f"b{i}", disabled=not is_my_turn):
                    make_move(i, my_identity)
                    st.rerun()
