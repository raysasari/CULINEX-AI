import os
import streamlit as st
from rag_chain import ask_culinex

st.set_page_config(
    page_title="CULINEX AI",
    page_icon=None,
    layout="wide"
)

# ==========================================
# CUSTOM CSS
# ==========================================

st.markdown("""
<style>
/* Warna background utama penuh atas sampai bawah */
.stApp,
[data-testid="stAppViewContainer"],
[data-testid="stMain"],
[data-testid="stHeader"],
[data-testid="stBottom"],
[data-testid="stBottom"] > div {
    background-color: #FFF7EF !important;
    color: #2B1A12;
}

/* Memastikan teks bawaan Streamlit terbaca jelas */
.stApp p, .stApp li, .stApp span, [data-testid="stChatMessageContent"] {
    color: #2B1A12;
}

[data-testid="stSidebar"] {
    background-color: #60351F;
}

[data-testid="stSidebar"] * {
    color: #FFF7EF !important;
}

/* Brand */
.brand {
    display: flex;
    align-items: center;
    gap: 10px;
    font-size: 26px;
    font-weight: 800;
    letter-spacing: 1px;
    color: #FFF7EF;
    padding: 15px 0 5px 0;
}

.brand span {
    color: #FF9A44 !important;
}

.chef-logo {
    width: 38px;
    height: 38px;
    flex-shrink: 0;
}

.tagline {
    color: #F5E6D8 !important;
    font-size: 13px;
    margin-bottom: 35px;
}

/* Hero */
.hero {
    padding: 55px 0 25px 0;
}

.eyebrow {
    color: #C25E1A;
    font-size: 13px;
    font-weight: 700;
    letter-spacing: 2px;
    text-transform: uppercase;
}

.hero h1 {
    color: #4A2513;
    font-size: 48px;
    font-weight: 800;
    line-height: 1.15;
    margin: 15px 0;
}

.hero p {
    color: #3A2316;
    font-size: 17px;
    line-height: 1.7;
}

/* Section title */
.section-title {
    color: #4A2513;
    font-size: 21px;
    font-weight: 700;
    margin-top: 35px;
    margin-bottom: 7px;
}

.section-subtitle {
    color: #422A1B;
    font-size: 14px;
    margin-bottom: 18px;
}

/* Samakan tinggi semua catalog card agar sejajar */
.catalog-card {
    background: #FFFFFF !important;
    border: 1px solid #EAD8C7 !important;
    border-radius: 16px !important;
    padding: 16px 18px 14px 18px !important;
    margin-top: 8px !important;
    margin-bottom: 10px !important;
    min-height: 168px !important;
    height: auto !important;
    display: flex !important;
    flex-direction: column !important;
    justify-content: space-between !important;
    transition: all 0.2s ease;
}

.catalog-card:hover {
    border-color: #C25E1A !important;
    box-shadow: 0 8px 22px rgba(96, 53, 31, 0.08);
}

.idea-number {
    display: inline-block;
    width: fit-content;
    color: #C25E1A;
    background: #FFF1E4;
    font-size: 12px;
    font-weight: 800;
    padding: 5px 10px;
    border-radius: 7px;
    margin-bottom: 8px;
}

.catalog-card h3 {
    color: #4A2513 !important;
    font-size: 17px !important;
    font-weight: 700 !important;
    line-height: 1.35 !important;
    margin: 2px 0 8px 0 !important;
    min-height: 46px;
}

.catalog-card p {
    color: #3A2316 !important;
    font-size: 13px !important;
    line-height: 1.4 !important;
    margin: 0 !important;
}

/* Samakan LEBAR dan TINGGI semua foto catalog card agar identik */
[data-testid="stHorizontalBlock"] [data-testid="stVerticalBlock"] > div:has([data-testid="stImage"]) {
    width: 100% !important;
    margin-top: 0 !important;
}

[data-testid="stColumn"] [data-testid="stImage"],
[data-testid="stColumn"] [data-testid="stImage"] > div,
[data-testid="stColumn"] [data-testid="stImage"] > div > div,
[data-testid="stColumn"] [data-testid="stImage"] picture {
    width: 100% !important;
    min-width: 100% !important;
    max-width: 100% !important;
    aspect-ratio: 4 / 3 !important;
    height: auto !important;
    min-height: 0 !important;
    max-height: none !important;
    margin: 0 0 8px 0 !important;
    padding: 0 !important;
    box-sizing: border-box !important;
    overflow: hidden !important;
    border-radius: 12px !important;
}

[data-testid="stColumn"] [data-testid="stImage"] img {
    width: 100% !important;
    min-width: 100% !important;
    max-width: 100% !important;
    height: 100% !important;
    min-height: 100% !important;
    max-height: 100% !important;
    aspect-ratio: 4 / 3 !important;
    box-sizing: border-box !important;
    object-fit: cover !important;
    object-position: center !important;
    border-radius: 12px !important;
    display: block !important;
}

/* Foto di dalam popup: ukuran sedang saja */
[data-testid="stDialog"] [data-testid="stImage"],
[data-testid="stDialog"] [data-testid="stImage"] > div,
[data-testid="stDialog"] [data-testid="stImage"] > div > div,
[data-testid="stDialog"] [data-testid="stImage"] picture {
    width: 100% !important;
    max-width: 480px !important;
    height: auto !important;
    min-height: unset !important;
    max-height: 280px !important;
    margin: 0 auto 10px auto !important;
}

[data-testid="stDialog"] [data-testid="stImage"] img {
    width: 100% !important;
    max-width: 480px !important;
    height: auto !important;
    min-height: unset !important;
    max-height: 280px !important;
    object-fit: cover !important;
    border-radius: 14px !important;
    display: block !important;
}
.modal-section-card {
    background: #FFFFFF;
    border: 1px solid #EAD8C7;
    border-radius: 14px;
    padding: 16px 18px;
    margin-top: 10px;
}

/* Bubble saran chat & tombol */
.suggestion-wrap {
    display: flex;
    flex-wrap: wrap;
    gap: 10px;
    margin-bottom: 14px;
}

.stButton > button {
    background-color: #FFFFFF !important;
    color: #3A2316 !important;
    border: 1px solid #DFC5AE !important;
    border-radius: 12px !important;
    padding: 8px 14px !important;
    min-height: 40px !important;
    font-size: 13px !important;
    font-weight: 600 !important;
    box-shadow: 0 3px 10px rgba(96, 53, 31, 0.05);
    transition: all 0.2s ease;
}

.stButton > button:hover {
    background-color: #FFF1E4 !important;
    border-color: #C25E1A !important;
    color: #C25E1A !important;
}

/* Kotak chat input & teks yang diketik user */
[data-testid="stChatInput"],
[data-testid="stChatInput"] > div {
    background-color: #FFFFFF !important;
    border: 1px solid #D9C3B0;
    border-radius: 14px;
}

[data-testid="stChatInput"] textarea {
    background-color: #FFFFFF !important;
    color: #2B1A12 !important;
}

[data-testid="stChatInput"] textarea::placeholder {
    color: #6B503F !important;
}

/* Footer */
.footer {
    color: #543C2E;
    text-align: center;
    font-size: 12px;
    font-weight: 500;
    padding: 35px 0 10px 0;
}
</style>
""", unsafe_allow_html=True) 

# ==========================================
# DATA KATALOG RESEP (3 MENU PER KATEGORI)
# ==========================================

RECIPES_CATALOG = [
    # --- 1. TELUR ---
    {
        "id": "orak-arik-telur-buncis",
        "title": "Orak arik telur buncis",
        "category": "Telur",
        "local_image": "assets/orakarik.jpg",
        "url": "/id/resep/4474114-orak-arik-telur-buncis",
        "ingredients": [
            "1 buah telur",
            "10 buncis",
            "3 bawang merah",
            "2 bawang putih",
            "6 cabe rawit",
            "1 sdm kecap manis",
            "Penyedap (garam gula atau penyedap lainnya)"
        ],
        "steps": [
            "Haluskan bawang merah, bawang putih dan cabai",
            "Iris buncis sesuai selera",
            "Tumis bumbu halus hingga harum",
            "Masukan buncis hingga agak layu",
            "Masukan penyedap",
            "Masukan telur, lalu campur dengan buncis di orak arik hingga rata.. tunggu sebentar lalu di orak arik lagi.. supaya matangnya sempurna (biar ga amis)",
            "Masukan kecap manis",
            "Masukan air sedikit biarkan menyusut dan meresap",
            "Koreksi rasa",
            "Jadi deh.. selamat menikmati"
        ]
    },
    {
        "id": "telur-kornet",
        "title": "Telur Kornet",
        "category": "Telur",
        "local_image": "assets/telurkornet.webp",
        "url": "/id/resep/4473838-telur-kornet",
        "ingredients": [
            "1/2 kaleng kornet",
            "2-3 buah bawang prei",
            "2 buah telur",
            "1 sdm tepung terigu",
            "secukupnya Cabe rawit",
            "2 jumput Garam",
            "1/2 sdt Merica",
            "1/2 sdm Saus tiram"
        ],
        "steps": [
            "Campur kornet, telur, bawang prei dan cabe yg sudah di iris tipis. Tambahkan garam merica saos tiram secukupnya dan tepung terigu. Goreng 1 sdm dulu setelah matang baru cek rasa. Dirasa sudah pas. Adonan siap di goreng."
        ]
    },
    {
        "id": "tahu-telur-surabaya",
        "title": "Tahu telur surabaya",
        "category": "Telur",
        "local_image": "assets/tahutelur.jpg",
        "url": "/id/resep/4473784-tahu-telur-surabaya",
        "ingredients": [
            "1 butir telur",
            "1 potong tahu putih goreng setengah matang",
            "1/2 siung bawang putih goreng",
            "1 sdm petis udang",
            "3 sdm kacang tanah goreng",
            "secukupnya Gula merah",
            "secukupnya Air",
            "Kucai secukupnya / seledri",
            "secukupnya Bawang goreng",
            "secukupnya Garam",
            "Kecap manis",
            "4 buah cabai rawit goreng",
            "Tauge",
            "Acar"
        ],
        "steps": [
            "Uleg kacang, cabai, bawang putih, gula merah, petis. Tambahkan air matang. Aduk rata. Sisihkan",
            "Potong tahu kecil-kecil. Sisihkan",
            "Kocok telur dan garam. Masukkan tahu ke telur. Goreng",
            "Campur telur goreng dan tauge dengan saus kacang. Aduk rata.",
            "Pindah ke piring, beri kecap manis secukupnya, taburi bawang goreng dan kucai/seledri. Tambahkan acar"
        ]
    },

    # --- 2. AYAM ---
    {
        "id": "ayam-woku-manado",
        "title": "Ayam Woku Manado",
        "category": "Ayam",
        "local_image": "assets/ayamwoku.jpg",
        "url": "/id/resep/4473027-ayam-woku-manado",
        "ingredients": [
            "1 Ekor Ayam Kampung (potong 12)",
            "2 Buah Jeruk Nipis",
            "2 Sdm Garam",
            "3 Ruas Kunyit",
            "7 Bawang Merah",
            "7 Bawang Putih",
            "10 Cabe Merah",
            "10 Cabe Rawit Merah (sesuai selera)",
            "3 Butir Kemiri",
            "2 Batang Sereh",
            "2 Lembar Daun Salam",
            "2 Ikat Daun Kemangi",
            "Penyedap Rasa",
            "1 1/2 Gelas Air"
        ],
        "steps": [
            "Cuci bersih ayam dan tiriskan. Lalu peras jeruk nipis (kalo gak ada jeruk nipis bisa pake cuka) dan beri garam. Aduk hingga merata dan diamkan selama 5 menit, biar ayam gak bau amis.",
            "Goreng ayam tersebut setengah matang, lalu tiriskan",
            "Haluskan bumbu menggunakan blender. Bawang merah, bawang putih, cabe merah, cabe rawit, kemiri dan kunyit. Oh iya kasih minyak sedikit yaa biar bisa di blender. Untuk sereh nya di geprek aja terus di buat simpul.",
            "Setelah bumbu di haluskan barulah di tumis. Jangan lupa sereh dan daun salamnya juga ikut di tumis. Di tumis sampai berubah warna ya",
            "Masukan ayam yang sudah di goreng setengah matang ke dalam bumbu yang sudah di tumis, dan diamkan 5 menit dulu. Biar bumbu meresap. Lalu tuangkan 1 1/2 Gelas air. Lalu tambahkan penyedap rasa (saya 3 Sdt, tapi sesuai selera ya) koreksi rasa dan Biar kan sampai mendidih",
            "Setelah masakan mendidih, lalu masukan daun kemangi yang sudah di potong potong. Masak lagi sekitar 10 menit. Jadi deh Ayam Woku Manadonya. Oh iyaa kalo mau di tambahkan potongan tomat merah juga bisa ko. Sesuai selera aja yaa"
        ]
    },
    {
        "id": "ayam-goreng-tulang-lunak",
        "title": "Ayam goreng tulang lunak",
        "category": "Ayam",
        "local_image": "assets/ayamgoreng.jpg",
        "url": "/id/resep/4471956-ayam-goreng-tulang-lunak",
        "ingredients": [
            "1 kg ayam (dipotong sesuai selera jangan kecil2 ya)",
            "2 batang serai (memarkan)",
            "4 lembar daun jeruk",
            "7 butir bawang putih (haluskan)",
            "1 sdm ketumbar (haluskan)",
            "3 ruas jari Laos (haluskan)",
            "3 ruas jari kunyit (haluskan)",
            "2 butir kemiri (haluskan)",
            "secukupnya Garam",
            "Secukupnya Air (tuk ukep ayam)",
            "Secukupnya Minyak goreng"
        ],
        "steps": [
            "Haluskan bumbu2nya (BaPut, ketumbar, kemiri, kunyit, Laos, garam) hingga halus, sisihkan",
            "Campur kan bumbu halus tadi dengan ayam yg sudah dicuci bersih dan sudah dipotong didalam panci presto. Uleni sampai tercampur rata.",
            "Tambahkan air hingga ayam tenggelam semua. Masukkan serai dan daun jeruk nya kedalam rendaman ayam. Tutup panci presto rebus/ ukep presto sampai kurleb 45 menit. Dengan api sedang.",
            "Setelah proses ukep presto selesai, tunggu suhu dingin ruang. Lalu goreng ayam dengan minyak goreng api sedang sampai ayam berwarna kecoklatan.",
            "Matang dan sajikan ayam selagi hangat bersama nasi putih, sambal dgn perasan jeruk nipis, lalapan."
        ]
    },
    {
        "id": "ayam-cabai-kawin",
        "title": "Ayam cabai kawin",
        "category": "Ayam",
        "local_image": "assets/ayamcabai.jpg",
        "url": "/id/resep/4473057-ayam-cabai-kawin",
        "ingredients": [
            "1/4 kg ayam",
            "3 buah cabai hijau besar",
            "7 buah cabai merah rawit",
            "3 siung bawang putih",
            "2 siung bawang merah",
            "secukupnya Gula",
            "secukupnya Garam",
            "1/4 buah tomat merah",
            "secukupnya Air",
            "secukupnya Minyak goreng"
        ],
        "steps": [
            "Panaskan minyak di dalam wajan. Setelah minyak panas masukkan ayam yang sudah dipotong dadu. Goreng hingga matang. Lalu tiriskan.",
            "Haluskan bawang putih, bawang merah, cabai hijau dan merah, tomat.",
            "Panaskan minyak didalam wajan. Setelah minyak panas, masukkan bumbu yang sudah halus. Tunggu sampai wangi. Masukkan ayam yang sudah di goreng. Tambahkan air, gula dan garam. Tunggu sampai bumbu meresap di ayam. Sajikan."
        ]
    },

    # --- 3. SAPI ---
    {
        "id": "beef-teriyaki",
        "title": "Beef Teriyaki",
        "category": "Sapi",
        "local_image": "assets/beefteriyaki.jpg",
        "url": "/id/resep/4473529-beef-teriyaki",
        "ingredients": [
            "250 gr daging sapi",
            "1 siung bawang bombai",
            "5 siung bawang putih",
            "1 sachet saus teriyaki (sy pk yg saor*, bsa diganti saus tiram)",
            "1 sdm kecap manis",
            "secukupnya garam",
            "secukupnya lada",
            "secukupnya gula",
            "secukupnya penyedap rasa"
        ],
        "steps": [
            "Potong kecil-kecil memanjang daging sapi, lalu cuci bersih",
            "Tambahkan garam dan lada diamkan selama kurleb 15 menit",
            "Iris bawang bombai dan bawang putih",
            "Tumis bawang bombai dan bawang putih, setelah harum masukkan daging",
            "Tumis daging sebentar lalu tambahkan saus teriyaki, kecap manis, garam, lada, gula dan penyedap rasa, beri air sedikit. Tutup wajannya agar panasnya merata",
            "Tunggu sampai daging matang, lalu garnish sesuai selera",
            "Beef teriyaki siap untuk disantap"
        ]
    },
    {
        "id": "rendang-sapi",
        "title": "Rendang Sapi",
        "category": "Sapi",
        "local_image": "assets/rendangsapi.jpg",
        "url": "/id/resep/4473035-rendang-sapi",
        "ingredients": [
            "1 kg daging sapi",
            "4 butir kelapa untuk 2L santan kental",
            "Bumbu dihaluskan: 200 gram Cabe merah, 1/2 cm Jahe, 2 sdm ketumbar sangrai, 10 butir kapulaga, 10 butir cengkeh, 2 butir bunga lawang, 1 buah biji pala, 13 butir bawang merah, 7 butir bawang putih, 25 buah cabe rawit (jika suka pedas)",
            "3 cm lengkuas dipipihkan",
            "2 buah serai dipipihkan",
            "3 lembar daun jeruk",
            "3 lembar daun salam",
            "2 lembar daun kunyit",
            "1/2 sdm garam (tambahkan jika kurang asin)",
            "1 sdt kaldu bubuk (optional)"
        ],
        "steps": [
            "Potong daging berlawanan dari seratnya",
            "Peras santan dari 4 butir kelapa tua menjadi 2 liter",
            "Haluskan bumbu",
            "Tuang santan dan bumbu ke dalam wajan anti lengket, masak hingga mendidih",
            "Kemudian masukkan daging, garam dan kaldu. Masak dengan api kecil sambil sesekali di aduk agar tidak gosong",
            "Sampai tahap ini dinamakan kalio, teruskan memasak hingga daging mulai mengering dan kehitaman",
            "Rendang siap dinikmati"
        ]
    },
    {
        "id": "tongseng-daging-sapi-pedas",
        "title": "Tongseng daging sapi pedas",
        "category": "Sapi",
        "local_image": "assets/tongsengdaging.jpg",
        "url": "/id/resep/4472871-tongseng-daging-sapi-pedas",
        "ingredients": [
            "300 gr daging sapi (iris tipis panjang)",
            "Bumbu halus: 7 siung bawang merah, 4 siung bawang putih, 2 cm jahe, 1,5 cm kunyit, 3 bh kemiri, 5 cabe merah keriting",
            "Bumbu pelengkap: 2 batang sereh, 2 daun salam, 2 daun jeruk, 5 bh cabe rawit merah utuh",
            "Toping: 1 bh tomat besar (iris sedang), Kol secukupnya menurut selera (iris sedang)"
        ],
        "steps": [
            "Tumis bumbu halus dengan sedikit minyak, tumis sampai matang dan mengental. Lalu masukkan daging sapi yang telah dipotong2 tadi. Lalu masukkan bumbu pelengkap. Tumis daging dengan bumbu sampai daging sapi berubah warna dan agak mengeluarkan minyak.",
            "Masukkan air secukupnya sekitar 1,5 liter biarkan mendidih sebentar lalu kecilkan api dan tutup panci. Tunggu sampai daging empuk..",
            "Setelah daging empuk masukkan kol dan tomat, masak sebentar saja agar tekstur kol agak crunchy.. angkat lalu sajikan"
        ]
    },

    # --- 4. IKAN ---
    {
        "id": "gurame-saus-padang",
        "title": "Gurame Saus Padang",
        "category": "Ikan",
        "local_image": "assets/guramesaus.jpg",
        "url": "/id/resep/4474009-gurame-saus-padang",
        "ingredients": [
            "Bahan utama: 1 ekor gurame",
            "Bumbu untuk saus: 4 siung bawang putih (cincang halus), 3 siung bawang merah (cincang halus), 15 bh cabai merah (giling), 7 buah cabai rawit iris tipis, 1/2 bawang bombay iris, Saus tiram, Saus tomat, Garam, Gula, Lada",
            "Pelengkap: 1 bh wortel iris tipis memanjang (opsional), 1 buah tomat potong dadu (opsional), 1 batang irisan daun bawang, 1 ruas jahe ukuran kecil iris tipis, Tepung maizena, 250 ml air",
            "Bumbu goreng ikan: Tepung beras, Tepung terigu, Garam, Jeruk nipis/lemon, Minyak sayur"
        ],
        "steps": [
            "Cuci bersih ikan gurame yang akan dimasak. Setelah itu lumuri ikan dengan air perasan jeruk nipis/lemon diamkan beberapa menit untuk menghilangkan bau amisnya",
            "Campur tepung terigu, tepung beras dan garam menjadi satu, kemudian lumuri ikan dengan tepung tersebut lalu goreng hingga matang lalu tiriskan. Pastikan minyak yang digunakan sudah panas ya biar ikannya tidak lengket.",
            "Tumis bawang merah bawang putih hingga harum, kemudian masukan cabai yang sudah giling, aduk rata",
            "Tambahkan bawang bombay, saus tiram saus tomat dan jahe, aduk sebentar lalu tambahkan 250ml air",
            "Kemudian tambahkan garam dan gula sesuai selera.",
            "Masukkan irisan cabai rawit dan daun bawang dan tomat. Aduk rata. Kemudian tambahkan larutan maizena agar saus mengental",
            "Jika tidak ada tepung maizena. Diamkan beberapa menit hingga kandungan air menyusut dan saus terlihat mengental",
            "Tes rasa. Jika sudah pas. Sajikan dan gurame saus padang siap disantap!"
        ]
    },
    {
        "id": "ikan-kembung-bakar-teflon",
        "title": "Ikan Kembung Bakar Teflon",
        "category": "Ikan",
        "local_image": "assets/ikankembung.jpg",
        "url": "/id/resep/4474225-ikan-kembung-bakar-teflon",
        "ingredients": [
            "1/2 kg ikan kembung sate, bersihkan",
            "1 buah jeruk sate/jeruk kunci",
            "1 sdm garam halus",
            "2 sdt lada bubuk",
            "1 sdm ketumbar bubuk"
        ],
        "steps": [
            "Kucuri ikan dengan jeruk, diamkan 5 menit",
            "Lumuri ikan dg garam, lada dan ketumbar bubuk, simpan d kulkas sekitar 30 menit",
            "Bakar d atas teflon yg d olesi mentega/ butter tipis dengan api yg kecil",
            "Balik untuk membakar kedua bagian ikan.",
            "Sajikan dengan cocolan sambal kecap"
        ]
    },
    {
        "id": "mujaer-asam-pedas-manis",
        "title": "Mujaer asam pedas manis",
        "category": "Ikan",
        "local_image": "assets/mj.jpg",
        "url": "/id/resep/4473689-mujaer-asam-pedas-manis",
        "ingredients": [
            "1/2 kg ikan mujaer",
            "2 buah Wortel potong korek api",
            "1 siung bawang bombai",
            "7 siung bawang putih",
            "13 cabai rawit",
            "4 siung bawang merah",
            "2 sendok makan Saos tomat",
            "2 sendok makan Saos tiram",
            "Garam & Merica",
            "100 ml air matang",
            "Jahe & Jeruk nipis"
        ],
        "steps": [
            "Bersihkan ikan sampai benar-benar bersih. Kerat-kerat dagingnya. Beri garam, merica, potongan jahe perasan jeruk nipis, dan 2 siung bawang uleg. Diamkan 10 menit",
            "Uleg 5 bawang putih yang tersisa. Potong bawang bombai dan bawang merah dan cabai rawit.",
            "Goreng ikan mujaer hingga matang, lalu sisihkan.",
            "Tumis bawang merah dan bawang bombai hingga wangi, masukkan bawang putih uleg. Tumis hingga wangi.",
            "Masukkan wortel, tambahkan air. Aduk-aduk. Tunggu hingga wortel hampir matang.",
            "Masukkan saos tomat dan saos tiram. Beri perasan jeruk nipis. Aduk-aduk Koreksi rasa. Jika sudah pas, masukkan ikan, aduk sebentar saja.",
            "Siap disajikan."
        ]
    },

    # --- 5. TAHU ---
    {
        "id": "martabak-tahu-pedas-kulit-lumpia",
        "title": "Martabak tahu pedas kulit lumpia",
        "category": "Tahu",
        "local_image": "assets/martabak.jpg",
        "url": "/id/resep/4472701-martabak-tahu-pedas-kulit-lumpia",
        "ingredients": [
            "12 lembar kulit lumpia",
            "4 buah tahu putih",
            "2 batang daun bawang (iris halus)",
            "1 batang daun seledri (iris halus)",
            "3 btr telur (pakai 2 aja krn agak besar)",
            "1 sdm terigu + 2 sdm air (sbgai lem kulit lumpia)",
            "Sckpnya minyak utk menggoreng",
            "Bumbu halus: 3 siung bawang putih, 1/2 bks lada/merica bubuk, Sckpnya garam gula dan kaldu bubuk",
            "3-4 cabe merah kriting iris serong",
            "2 buah wortel agak kecil parut kasar"
        ],
        "steps": [
            "Haluskan tahu putih campur semua bahan kecuali kulit lumpia (icip rasa)",
            "Ambil 1 lbr kulit lumpia beri 1 sdm adonan tahu ditengahnya lalu lipat (seperti amplop) dgn rapi, lalu beri lem disetiap sisisnya spy tdk terbuka pd saat digoreng, lakukan hingga habis",
            "Panaskan minyak diatas wajan dgn api sedang cenderung kecil, goreng martabak sampai kecoklatan angkat dan tiriskan",
            "Martabak tahu pedas kulit lumpia siap dihidangkan"
        ]
    },
    {
        "id": "batagor-rumahan-anti-gagal",
        "title": "Batagor (Bakso Tahu Goreng) ala rumahan anti gagal",
        "category": "Tahu",
        "local_image": "assets/bakso.jpg",
        "url": "/id/resep/4473611-batagor-bakso-tahu-goreng-ala-rumahan-anti-gagal",
        "ingredients": [
            "Bahan batagor: 3 kotak ukuran kecil tahu kuning, 5 sdm tepung terigu, 1/2 sdm mentega (supaya kriuk2), 2 buah bawang putih, Garam, Merica, Air putih matang (secukupnya)",
            "Bahan saus: 2 sdm saus cabe, 1/2 siung bawang putih, 2 cabe rawit (sesuai selera), Kecap (secukupnya), Air matang (secukupnya)"
        ],
        "steps": [
            "Haluskan tahu kuning, bawang putih, garam merica (hingga lumat)",
            "Tambahkan mentega, tepung terigu kedalam adonan tahu dan beri air hingga lembek tapi jangan sampai encer ya. Koreksi rasa",
            "Siapkan wajan dengan minyak, goreng adonan yang telah dibuat (pakai 2 sendok buat bikin kecil2). Angkat dan tata di mangkuk.",
            "Haluskan bawang putih, cabai rawit",
            "Tumis bawang putih dan cabai yang sudah di haluskan hingga harum.",
            "Masukkan saus, kecap, garam. Koreksi rasa",
            "Batagor dan sausnya siap untuk dinikmati"
        ]
    },
    {
        "id": "sayur-sutace-sop-tahu-ceker",
        "title": "Sayur Sutace (sop tahu ceker)",
        "category": "Tahu",
        "local_image": "assets/sop.jpeg",
        "url": "/id/resep/4473647-sayur-sutace-sop-tahu-ceker",
        "ingredients": [
            "1/2 kg ceker ayam",
            "4 buah wortel ukuran sedang",
            "Kol secukupnya",
            "Daun bawang & Seledri secukupnya",
            "4 buah tahu kuning",
            "Garam, Gula putih, Penyedap rasa, Lada bubuk",
            "Jeruk nipis",
            "2 siung Bawang Putih & 2 siung Bawang merah"
        ],
        "steps": [
            "Bersihkan ceker, lalu rebus selama 3-4 menit pakai jeruk nipis biar gk terlalu bau",
            "Tiriskan ceker",
            "Potong2 tahu, lalu goreng set mateng, tiriskan",
            "Potong2 sayur, cuci hingga bersih.",
            "Haluskan bawang merah dan bawang putih.",
            "Panaskan sedikit minyak masukan bawang yg sudah di haluskan, oseng2 hingga tercium wangi",
            "Masukan sayur, tambahkan air, garam, gula putih dan penyedap rasa secukupnya.",
            "Tunggu hingga sayur hampir matang, masukan ceker, dan tahu.",
            "Tutup wajan hingga kaldu meresap kedalam ceker dan tahu.",
            "Setelah matang, tuang ke mangkok, siap di santap"
        ]
    },

    # --- 6. TEMPE ---
    {
        "id": "orek-tempe-manis-pedas",
        "title": "Orek tempe manis pedas super simple",
        "category": "Tempe",
        "local_image": "assets/orek.jpg",
        "url": "/id/resep/4474061-orek-tempe-manis-pedas-super-simple",
        "ingredients": [
            "1 papan Tempe",
            "3 buah cabe gendot",
            "3 buah cabe keriting",
            "3 buah cabe rawit merah",
            "2 siung bawang merah",
            "1 siung bawang putih",
            "Kecap manis",
            "Saus tiram & Saus tomat",
            "Kaldu bubuk, Garam, Gula"
        ],
        "steps": [
            "Potong2 tempe sesuai selera lalu goreng sebentar.",
            "Tumis duo bawang dan semua cabe (cabe bisa sesuai selera) sampai harum. Masukkan tempe, kecap, saus tiram, saus tomat, kaldu bubuk, gulgar, dan tambahkan air satu gelas belimbing. Aduk2 dan tutup wajan.",
            "Saat air sudah menyusut dan kuah kecap mengental. Cek rasa. Klo sudah oke. Matikan api. Sajikan."
        ]
    },
    {
        "id": "penyet-tempe-sambel-korek",
        "title": "Penyet Tempe Sambel Korek Kemangi",
        "category": "Tempe",
        "local_image": "assets/penyet.jpg",
        "url": "/id/resep/4473809-penyet-tempe-sambel-korek-kemangi",
        "ingredients": [
            "2 buah tempe",
            "1 genggam Daun kemangi",
            "15 cabe rawit",
            "2 siung bawang putih",
            "Gula & Garam"
        ],
        "steps": [
            "Iris tempe jd beberapa potong, bumbui dg bawang putih dan garam. Goreng sampai kering",
            "Ulek cabe rawit dan 1 siung bawang putih ukuran besar tambah gula garam sesuai selera",
            "Setelah halus tuang minyak goreng panas bekas goreng tempe td",
            "Penyet tempe diatas sambel dan beri daun kemangi",
            "Tempe penyet siap disantap"
        ]
    },
    {
        "id": "nugget-tempe",
        "title": "Nugget tempe",
        "category": "Tempe",
        "local_image": "assets/nugget.jpg",
        "url": "/id/resep/4473715-nugget-tempe",
        "ingredients": [
            "1 papan tempe dihaluskan (dikukus dulu)",
            "1 buah wortel (parut kasar)",
            "2 batang daun bawang (di iris kasar)",
            "1 butir telur",
            "3 butir bawang merah (di iris lalu di goreng)",
            "3 butir bawang putih (di haluskan)",
            "5 sdm tepung terigu",
            "Secukupnya garam, lada & penyedap rasa",
            "secukupnya Tepung panir",
            "secukupnya Minyak goreng"
        ],
        "steps": [
            "Campur tempe, wortel, daun bawang & bumbu yg sudah dihaluskan, beri garam, lada & penyedap rasa, tes rasa lalu masukkan telur",
            "Bentuk adonan sesuai selera lalu gulingkan di tepung panir",
            "Goreng hingga matang",
            "Sajikan dengan saos sambal"
        ]
    },

    # --- 7. UDANG ---
    {
        "id": "lumpia-udang-kulit-tahu",
        "title": "Lumpia udang kulit tahu ala fe'",
        "category": "Udang",
        "local_image": "assets/lumpia.jpg",
        "url": "/id/resep/4448366-lumpia-udang-kulit-tahu-ala-fe",
        "ingredients": [
            "50 gram ayam potong kotak kecil",
            "200 gram udang besar potong kecil",
            "1 lembar daun bawang iris halus",
            "1/2 sdt garam halus & 1/2 sdt gula & 1/4 sdt merica bubuk",
            "1 sdt kecap ikan, 1 sdt saus raja rasa, 1 sdt saus tiram, 1 sdt minyak wijen",
            "1 sdm tepung sagu & 1 sdt tepung terigu",
            "1 butir telur ambil bagian putihnya saja, kocok lepas",
            "2 lembar kembang tahu kering / kulit tahu direndam sebentar"
        ],
        "steps": [
            "Campur ayam & udang dengan semua bumbu & daun bawang, aduk rata. Sesudah rata masukkan tepung sagu, terigu & putih telur. Aduk rata.",
            "Isikan ke lembaran kulit kembang tahu & lipat seperti melipat lumpia, sambil dipadatkan agar rapi & bentuk agak pipih jangan terlalu bulat. Olesi putih telur diujung lipatan agar merekat rapat.",
            "Kukus sekitar 15 menit hingga matang. Angkat dinginkan. Siap digoreng dengan api kecil sebentar hingga kuning keemasan.",
            "Sajikan dengan dipotong diagonal serong dan cocolan saus sambal."
        ]
    },
    {
        "id": "bakso-ayam-udang-keto",
        "title": "Bakso Ayam Udang Keto",
        "category": "Udang",
        "local_image": "assets/baksoudang.jpg",
        "url": "/id/resep/4474544-bakso-ayam-udang-keto",
        "ingredients": [
            "400 gr ayam giling",
            "250 gr udang kupas",
            "3 telur ayam utuh kocok",
            "30 ml minyak goreng",
            "1/2 sdt baking powder",
            "secukupnya garam, lada",
            "2 sdm bawang goreng haluskan",
            "secukupnya Bawang merah & putih",
            "1/2 sdt minyak wijen",
            "Karageenan secukupnya (pengenyal)",
            "Es batu 8 keping kotak"
        ],
        "steps": [
            "Campur semua bahan dalam food processor, kecuali daun bawang dan minyak goreng.",
            "Tuang dalam baskom lalu taburi daun bawang dan minyak goreng, uleni rata. Lalu simpan 2 jam dlm kulkas.",
            "Panaskan minyak di wajan dgn api sedang. Bulatkan adonan dengan menggunakan dua sendok. Lalu goreng sampai matang."
        ]
    },
    {
        "id": "udang-ala-pop-corn",
        "title": "Udang ala pop corn",
        "category": "Udang",
        "local_image": "assets/udang.webp",
        "url": "/id/resep/4418156-udang-ala-pop-corn",
        "ingredients": [
            "1/4 kg udang basah ukuran sedang",
            "1 bungkus tepung ayam super crispy",
            "secukupnya Air matang",
            "Minyak untuk menggoreng"
        ],
        "steps": [
            "Buang kepala dan cangkang udang, lalu cuci bersih udang.",
            "Tepung bumbu dibagi jadi 2 adonan: adonan basah dan adonan kering.",
            "Masukkan udang ke dalam adonan tepung bumbu kering sambil ditekan2. Lalu masukkan ke adonan basah, lalu masukkan lagi ke adonan tepung bumbu kering sambil ditekan2 agar tepung menempel sempurna.",
            "Panaskan minyak goreng. Lalu goreng udang sampai kuning keemasan.",
            "Angkat, tiriskan, dan sajikan selagi hangat."
        ]
    },

    # --- 8. KAMBING ---
    {
        "id": "sate-kambing",
        "title": "Sate Kambing",
        "category": "Kambing",
        "local_image": "assets/satekambing.jpg",
        "url": "/id/resep/4470066-sate-kambing",
        "ingredients": [
            "500 gr Daging kambing & Daun pepaya (untuk melunakkan)",
            "Bumbu halus: 4 siung bamer, 4 siung baput, 2 cm jahe, 1 sdt ketumbar, 1/2 sdt lada bubuk, 1/2 sdt Garam, 1 sdm air asam jawa",
            "Bahan sambel kecap: Kecap manis sesuai selera, Cabe rawit, Bamer, Tomat, Jeruk limau"
        ],
        "steps": [
            "Cuci bersih daging kambing, potong kotak, bungkus didalam lapisan daun pepaya (30 menit)",
            "Setelah 30 menit, keluarkan daging dr daun pepaya, campurkan dengan bumbu yang sudah dihaluskan, diamkan 15 menit",
            "Susun daging pada tusuk sate kurang lebih 4-5 potong per tusuk",
            "Bakar (bisa pakai arang / teflon)",
            "Bolak balik sate hingga benar-benar matang",
            "Sajikan dengan sambal kecap"
        ]
    },
    {
        "id": "rabeg-kambing",
        "title": "Rabeg Kambing",
        "category": "Kambing",
        "local_image": "assets/rabeg.webp",
        "url": "/id/resep/4469170-rabeg-kambing",
        "ingredients": [
            "1 kg daging kambing bagian paha beserta tulang",
            "Bumbu halus: 100 gr cabe, 7 siung bawang putih, 8 siung bawang merah, 7 butir kemiri, 2 cm jahe, 1 ruas kunyit, 1/2 sdt klabet, 1/2 sdt jinten",
            "Bumbu lain: 1 batang sereh, 3 lembar daun salam, 2 cm kayu manis, 5 butir cengkeh, 3 kapulaga hijau, 5 sdm kecap manis, Garam, Gula",
            "Pelengkap: Acar & Bawang goreng"
        ],
        "steps": [
            "Tumis bumbu halus hingga harum. Masukan bumbu-bumbu lain kecuali kecap.",
            "Masukan daging kambing. Aduk sampai daging terbalut bumbu dan berubah warna",
            "Pindahkan tumisan daging ke panci. Tambahkan air. Beri kecap, gula dan garam. Masak sampai daging empuk dan air tinggal sedikit",
            "Sajikan dengan nasi dan pelengkap"
        ]
    },
    {
        "id": "gulai-kambing",
        "title": "Gulai kambing",
        "category": "Kambing",
        "local_image": "assets/gulai.jpeg",
        "url": "/id/resep/4467084-gulai-kambing",
        "ingredients": [
            "500 gram daging kambing",
            "Bumbu: sesuai selera Santan, 2 btng serai memarkan, 5 lembar Daun Salam & jeruk, sesuai selera Cabe, 2 btr Cengkeh",
            "Bumbu halus: 5 siung bawang merah, 4 siung bawang putih, 5 butir kemiri, 2 cm kunyit, 2 cm jahe, 2 cm lengkuas, 1 sdt ketumbar, Merica, pala, garam, gula secukupnya"
        ],
        "steps": [
            "Rebus daging kambing dgn jahe kurang lebih 20 menit lalu buang airnya, cuci bersih",
            "Tumis bumbu yg sudah dihaluskan, masukan semua bahan dan bumbu",
            "Rebus sampai empuk",
            "Terakhir masukan santan, tes rasa",
            "Sajikan di mangkok"
        ]
    }
]


def get_recipe_image(recipe: dict):
    local_path = recipe.get("local_image")
    if local_path and os.path.exists(local_path):
        return local_path
    return None


def render_recipe_card_content(recipe: dict):
    img_src = get_recipe_image(recipe)
    if img_src:
        st.image(img_src, width="stretch")

    st.caption(f"Kategori: {recipe['category']}  •  Link Dataset: {recipe['url']}")

    col_ing, col_step = st.columns([1, 1.4])
    with col_ing:
        st.markdown('<div class="modal-section-card">', unsafe_allow_html=True)
        st.markdown("#### Bahan-bahan")
        for ing in recipe["ingredients"]:
            st.markdown(f"- {ing}")
        st.markdown("</div>", unsafe_allow_html=True)

    with col_step:
        st.markdown('<div class="modal-section-card">', unsafe_allow_html=True)
        st.markdown("#### Langkah Memasak")
        for step_no, step_txt in enumerate(recipe["steps"], start=1):
            st.markdown(f"**{step_no}.** {step_txt}")
        st.markdown("</div>", unsafe_allow_html=True)


if hasattr(st, "dialog"):
    @st.dialog("Detail Resep Masakan", width="large")
    def show_recipe_dialog(recipe: dict):
        st.markdown(f"### {recipe['title']}")
        render_recipe_card_content(recipe)
else:
    show_recipe_dialog = None


# ==========================================
# SIDEBAR
# ==========================================

if "page" not in st.session_state:
    st.session_state.page = "Home"

with st.sidebar:

    st.markdown("""
    <div class="brand">
        <svg class="chef-logo" viewBox="0 0 64 64"
             xmlns="http://www.w3.org/2000/svg">
            <path d="M17 31
                     C8 27 10 14 21 13
                     C23 3 39 3 43 13
                     C55 12 59 26 48 32
                     L46 45 L18 45 Z"
                  fill="#FFF7EF"/>
            <path d="M17 34 L48 34 L46 48
                     Q32 53 18 48 Z"
                  fill="#E98532"/>
            <path d="M14 49 Q32 55 50 49
                     L50 55 Q32 62 14 55 Z"
                  fill="#FFF7EF"/>
        </svg>
        <div>CULINEX <span>AI</span></div>
    </div>
    """, unsafe_allow_html=True)

    st.markdown(
        '<div class="tagline">Your Personal Recipe Assistant</div>',
        unsafe_allow_html=True
    )

    st.divider()

    page = st.radio(
        "MENU",
        ["Home", "Recipes", "About"],
        key="page"
    )

    st.divider()

    st.caption("INDONESIAN RECIPE ASSISTANT")
    st.caption("Cook Smart. Eat Happy.")


# ==========================================
# HOME
# ==========================================

if page == "Home":

    st.markdown("""
    <div class="hero">
        <div class="eyebrow">YOUR PERSONAL COOKING ASSISTANT</div>
        <h1>Discover what<br>to cook today.</h1>
        <p>
        Find recipes, explore ingredients, and get cooking ideas
        from our Indonesian recipe collection.
        </p>
    </div>
    """, unsafe_allow_html=True)

    st.markdown("""
    <div class="section-title">Ask CULINEX AI</div>
    <div class="section-subtitle">
        Tell us what ingredients you have or what you want to cook.
    </div>
    """, unsafe_allow_html=True)

    if "messages" not in st.session_state:
        st.session_state.messages = []

    suggestions = [
        "Resep olahan telur yang simpel dan enak",
        "Ide masakan ayam khas Indonesia",
        "Rekomendasi makanan pedas buat makan siang",
        "Punya stok tahu, telur, dan kecap, masak apa ya?"
    ]

    st.markdown('<div class="suggestion-wrap">', unsafe_allow_html=True)
    cols = st.columns(len(suggestions))
    clicked_suggestion = None
    for idx, text in enumerate(suggestions):
        with cols[idx]:
            if st.button(text, key=f"saran_{idx}"):
                clicked_suggestion = text
    st.markdown('</div>', unsafe_allow_html=True)

    for message in st.session_state.messages:
        with st.chat_message(message["role"]):
            st.write(message["content"])

    prompt = st.chat_input("What would you like to cook today?")
    user_input = prompt or clicked_suggestion

    
    
    if user_input:
        st.session_state.messages.append({
            "role": "user",
            "content": user_input
        })

        try:
            with st.spinner("CULINEX AI sedang mencari resep..."):
                answer, docs, question_type = ask_culinex(user_input)

        except Exception as e:
            answer = f"Maaf, terjadi kesalahan saat mencari resep: {e}"

        st.session_state.messages.append({
            "role": "assistant",
            "content": answer
        })

        st.rerun()

    st.markdown("""
    <div class="footer">
        CULINEX AI &nbsp; | &nbsp; Cook Smart. Eat Happy.
    </div>
    """, unsafe_allow_html=True)


# ==========================================
# RECIPES (CATALOG CARD SEJAJAR + POPUP)
# ==========================================

elif page == "Recipes":

    st.markdown("""
    <div class="hero">
        <div class="eyebrow">CULINEX COLLECTION</div>
        <h1>Explore Recipes.</h1>
        <p>Katalog 3 menu pilihan per kategori. Klik <b>Lihat Resep</b> untuk membuka kartu bahan dan cara memasaknya.</p>
    </div>
    """, unsafe_allow_html=True)

    all_categories = ["Semua", "Telur", "Ayam", "Sapi", "Ikan", "Tahu", "Tempe", "Udang", "Kambing"]
    selected_category = st.selectbox("Filter Kategori", all_categories)

    categories_to_show = (
        ["Telur", "Ayam", "Sapi", "Ikan", "Tahu", "Tempe", "Udang", "Kambing"]
        if selected_category == "Semua"
        else [selected_category]
    )

    if "inline_open_id" not in st.session_state:
        st.session_state.inline_open_id = None

    for cat in categories_to_show:
        st.markdown(
            f'<div class="section-title">Kategori: {cat}</div>',
            unsafe_allow_html=True
        )
        cat_recipes = [r for r in RECIPES_CATALOG if r["category"] == cat][:3]
        cols = st.columns(3)

        for idx, recipe in enumerate(cat_recipes):
            with cols[idx]:
                st.markdown(f"""
                <div class="catalog-card">
                    <div class="idea-number">{recipe["category"]} • 0{idx + 1}</div>
                    <h3>{recipe["title"]}</h3>
                    <p>{len(recipe["ingredients"])} bahan • {len(recipe["steps"])} langkah masak</p>
                </div>
                """, unsafe_allow_html=True)

                img_src = get_recipe_image(recipe)
                if img_src:
                    st.image(img_src, width="stretch")
                if st.button("Lihat Resep", key=f"btn_{recipe['id']}", use_container_width=True):
                    if show_recipe_dialog is not None:
                        show_recipe_dialog(recipe)
                    else:
                        st.session_state.inline_open_id = (
                            None if st.session_state.inline_open_id == recipe["id"] else recipe["id"]
                        )

                if show_recipe_dialog is None and st.session_state.inline_open_id == recipe["id"]:
                    with st.container(border=True):
                        st.markdown(f"#### {recipe['title']}")
                        render_recipe_card_content(recipe)

    st.markdown("""
    <div class="footer">
        CULINEX AI &nbsp; | &nbsp; Cook Smart. Eat Happy.
    </div>
    """, unsafe_allow_html=True)




# ==========================================
# ABOUT
# ==========================================

elif page == "About":

    st.markdown("""
    <div class="hero">
        <div class="eyebrow">ABOUT THE PROJECT</div>
        <h1>About CULINEX AI.</h1>
        <p>
            A Generative AI-powered recipe assistant
            designed to help users discover recipes
            based on available ingredients or dish names.
        </p>
    </div>
    """, unsafe_allow_html=True)

    # About the Project
    st.markdown("""
    <div class="section-title">About the Project</div>
    """, unsafe_allow_html=True)

    st.write("""
    CULINEX AI is a Generative AI project developed
    as an AI-powered recipe assistant.

    It helps users discover recipes based on available
    ingredients or dish names.

    Developed as part of a class project by
    **Class 3 AIDA 2 – Group 3**.
    """)

    # Project Members
    st.markdown("""
    <div class="section-title">Project Members</div>
    """, unsafe_allow_html=True)

    st.markdown("""
    <div class="info-card">
        <p>• Aulia Neysyabilla</p>
        <p>• Raysa Sari Dewi</p>
        <br>
        <strong>Project Supervisor</strong>
        <p>M. Riza Iqbal Latief, S.T.</p>
    </div>
    """, unsafe_allow_html=True)

    # Technologies & Tools
    st.markdown("""
    <div class="section-title">Technologies & Tools</div>
    """, unsafe_allow_html=True)

    st.markdown("""
    <div class="info-card">
        <p><strong>Programming Language</strong><br>Python</p>
        <p><strong>Framework & Libraries</strong><br>
        LangChain · Streamlit · Hugging Face Sentence Transformers</p>
        <p><strong>Language Model (LLM)</strong><br>
        GLM-4-7-Flash:Free (Kenari API)</p>
        <p><strong>Embedding Model</strong><br>
        paraphrase-multilingual-MiniLM-L12-v2</p>
        <p><strong>AI Architecture</strong><br>
        Retrieval-Augmented Generation (RAG)</p>
        <p><strong>Vector Database</strong><br>
        ChromaDB</p>
    </div>
    """, unsafe_allow_html=True)

    # Database & Dataset
    st.markdown("""
    <div class="section-title">Database & Dataset</div>
    """, unsafe_allow_html=True)

    st.write("""
    - **Vector Database:** ChromaDB
    - **Dataset Source:** Kaggle – Indonesian Food Recipes by *canggih*
    - **Recipe Categories:** Chicken, Fish, Eggs, Beef,
      Goat, Tempeh, Tofu, and Shrimp.
    """)

    # User Interface & Design
    st.markdown("""
    <div class="section-title">User Interface & Design</div>
    """, unsafe_allow_html=True)

    st.markdown("""
    <div class="info-card">
        <p>• Streamlit</p>
        <p>• Custom CSS</p>
        <p>• HTML</p>
        <p>• SVG</p>
    </div>
    """, unsafe_allow_html=True)


    # Footer
    st.markdown("""
    <div class="footer">
        CULINEX AI &nbsp; | &nbsp; Cook Smart. Eat Happy.
    </div>
    """, unsafe_allow_html=True)
