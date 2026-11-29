from flask import Flask, request, jsonify
import random, sqlite3, time, os
app = Flask(__name__)
DB = "tutien.db"
CANH_GIOI = ["Luyện Khí","Trúc Cơ","Kim Đan","Nguyên Anh","Hóa Thần","Luyện Hư","Hợp Thể","Đại Thừa","Độ Kiếp","Phi Thăng","Tiên Nhân","Chân Tiên","Kim Tiên","Thái Ất Kim Tiên","Đại La Kim Tiên","Tiên Quân","Tiên Vương","Tiên Đế","Tiên Tôn","Đạo Tổ"]
TU_VI_CAN = [500,1000,2000,4000,8000,16000,32000,64000,128000,256000,500000,1000000,2000000,5000000,10000000,20000000,50000000,100000000,200000000,500000000]

def init():
    conn = sqlite3.connect(DB); c = conn.cursor()
    c.execute('''CREATE TABLE IF NOT EXISTS players (user_id TEXT PRIMARY KEY, ten TEXT, tu_vi INTEGER, canh_gioi INTEGER, linh_thach INTEGER, linh_can TEXT, cong_phap TEXT, he_so REAL, dang_be_quan INTEGER, bat_dau INTEGER, het INTEGER, nhan INTEGER, dan INTEGER, last_tl INTEGER, last_lx INTEGER, gioi_tinh TEXT, toc TEXT, mat TEXT, trang_phuc TEXT, khi_chat TEXT, mau INTEGER, suc_manh INTEGER, tong TEXT)''')
    c.execute('''CREATE TABLE IF NOT EXISTS tongmon (ten TEXT PRIMARY KEY, chu TEXT, cap INTEGER, quy INTEGER, thanhvien TEXT)''')
    c.execute('''CREATE TABLE IF NOT EXISTS player_tong (user_id TEXT PRIMARY KEY, tong TEXT, chuc TEXT)''')
    c.execute('''CREATE TABLE IF NOT EXISTS xem_hoso (bi_xem_id TEXT, nguoi_xem_id TEXT, ten TEXT, thoi_gian INTEGER)''')
    conn.commit(); conn.close()
init()
def get_p(uid):
    conn = sqlite3.connect(DB); c = conn.cursor(); c.execute("SELECT * FROM players WHERE user_id=?", (uid,)); r = c.fetchone(); conn.close(); return r
def save(p):
    conn = sqlite3.connect(DB); c = conn.cursor(); c.execute("INSERT OR REPLACE INTO players VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)", p); conn.commit(); conn.close()
def get_tang(tv, cg):
    t = int(tv / (TU_VI_CAN[cg]/9)) + 1
    return 9 if t > 9 else t
def tong_cap(cg, tang): return cg*9+tang
def thanh(tv, can):
    tl = tv/can if can else 0; s = int(tl*10); return f"[{'█'*s}{'░'*(10-s)}] {int(tl*100)}%"

# --- DANH SÁCH QUÁI THEO CẤP ---
QUAI = [
    ("Thỏ Linh", 10, 50, 20), ("Gà Rừng", 20, 80, 30), ("Sói Xám", 50, 150, 60),
    ("Hổ Yêu", 100, 300, 120), ("Xà Yêu", 200, 500, 200), ("Hắc Hùng", 400, 900, 350),
    ("Ma Thú", 800, 1500, 600), ("Long Xà", 1500, 3000, 1000), ("Phượng Hoàng Non", 3000, 6000, 2000),
    ("Ma Vương", 6000, 12000, 4000), ("Thiên Ma", 12000, 25000, 8000), ("Thần Thú Cổ", 30000, 60000, 15000)
]
# --- THẦN DÂN / NPC ---
NPC = {
    "lao vuong": {"ten": "Lão Vương - Chủ Quán Trà", "cau": ["Ngươi mới tới à? Uống chén trà rồi hẵng tu luyện!", "Tu tiên khó lắm, năm xưa ta cũng từng là Luyện Khí tầng 9...", "Muốn mạnh thì đi đánh quái, đừng ngồi không!", "Tông môn Thiên Kiếm dạo này tuyển người đó, ngươi thử xem?"]},
    "tieu linh": {"ten": "Tiểu Linh - Tiểu Muội", "cau": ["Sư huynh! Huynh đẹp trai quá đi!", "Muội mới hái được Linh Thảo, huynh có muốn không?", "Huynh dẫn muội đi đánh quái đi, muội sợ lắm!", "Huynh mà lên Nguyên Anh là muội gả cho huynh luôn!"]},
    "than dan": {"ten": "Thần Dân - Dân Làng", "cau": ["Đại nhân! Ngài là tiên nhân cứu làng con!", "Làng con bị yêu quái quấy phá, đại nhân giúp với!", "Con có 10 linh thạch, đại nhân cầm lấy!", "Nghe nói trong rừng có bảo vật, đại nhân đi thử xem?"]},
    "lao gia": {"ten": "Lão Giả Bí Ẩn", "cau": ["Tiểu tử, ngươi có Hỗn Độn Linh Căn đó, ta nhìn ra rồi!", "Muốn đột phá nhanh? Đi bế quan 8 tiếng đi!", "Ta có bí kíp, ngươi muốn không? Đánh quái 10 con ta cho!", "Thiên đạo bất công, chỉ có kẻ mạnh mới sống sót!"]},
    "tien nu": {"ten": "Tiên Nữ - Bạch Tuyết", "cau": ["Chào đạo hữu, ngươi trông rất có khí chất!", "Ta đang tìm người song tu, ngươi có muốn không?", "Ngươi mà đẹp trai là ta thích lắm!", "Đừng tu luyện mãi, ra nói chuyện với ta đi!"]}
}

@app.route("/webhook", methods=["POST"])
def webhook():
    data = request.json or {}
    try:
        msg_goc = data.get("message", {}).get("text", "").strip()
        msg = msg_goc.lower()
        if msg.startswith("/"): msg = msg[1:]
        uid = data.get("sender", {}).get("id", "test")
        ten_zalo = data.get("sender", {}).get("name", "Đạo Hữu")
    except: return jsonify({"message": "Lỗi"})
    p = get_p(uid)

    # ============ 1. TẠO HỒ SƠ + NGOẠI HÌNH ============
    if msg == "batdau":
        if p: return jsonify({"message": "Bạn đã có acc! Gõ /hosocua toi"})
        return jsonify({"message": """CHÀO MỪNG ĐẾN TU TIÊN GIỚI!
Để tạo hồ sơ, gõ theo cú pháp:
 /taohoso Tên | Nam/Nữ | Tóc | Mắt | Trang Phục | Khí Chất

VD:
 /taohoso Diệp Phàm | Nam | Tóc Trắng | Mắt Đỏ | Áo Đen | Lạnh Lùng
 /taohoso Bạch Tuyết | Nữ | Tóc Đen Dài | Mắt Xanh | Váy Trắng | Dịu Dàng

Gợi ý:
 Tóc: Tóc Đen, Tóc Trắng, Tóc Đỏ, Tóc Xanh, Tóc Vàng
 Mắt: Mắt Đỏ, Mắt Xanh, Mắt Vàng, Mắt Tím, Mắt Đen
 Trang Phục: Áo Đen, Áo Trắng, Váy Hồng, Giáp Vàng, Áo Rách
 Khí Chất: Lạnh Lùng, Dịu Dàng, Ngạo Nghễ, Đáng Yêu, Bí Ẩn"""})
    if msg.startswith("taohoso"):
        if p: return jsonify({"message": "Bạn đã có acc rồi!"})
        try:
            nd = msg_goc[8:].strip()
            parts = [x.strip() for x in nd.split("|")]
            ten, gt, toc, mat, tp, kc = parts[0], parts[1], parts[2], parts[3], parts[4], parts[5]
        except: return jsonify({"message": "Sai cú pháp! Gõ: /taohoso Tên | Nam/Nữ | Tóc | Mắt | Trang Phục | Khí Chất\nVD: /taohoso Diệp Phàm | Nam | Tóc Trắng | Mắt Đỏ | Áo Đen | Lạnh Lùng"})
        r = random.randint(1,100)
        if r <= 40: lc, hs = "Phàm Linh Căn", 1.0
        elif r <= 70: lc, hs = "Chân Linh Căn", 1.5
        elif r <= 85: lc, hs = "Thiên Linh Căn", 2.0
        elif r <= 95: lc, hs = "Dị Linh Căn", 3.0
        else: lc, hs = "Hỗn Độn Linh Căn", 5.0
        cp = random.choice(["Luyện Khí Quyết","Thanh Vân Kiếm Quyết","Huyền Âm Quyết"])
        save((uid, ten, 0, 0, 100, lc, cp, hs, 0, 0, 0, 0, 5, 0, 0, gt, toc, mat, tp, kc, 100, 10, ""))
        return jsonify({"message": f"""ĐÃ TẠO HỒ SƠ THÀNH CÔNG!
👤 Tên: {ten} ({gt})
💇 Tóc: {toc}
👁️ Mắt: {mat}
👘 Trang Phục: {tp}
✨ Khí Chất: {kc}
🌱 Linh Căn: {lc}
📖 Công Pháp: {cp}
❤️ Máu: 100 | 💪 Sức Mạnh: 10
Gõ /hosocua toi để xem hồ sơ đầy đủ!"""})

    if not p: return jsonify({"message": "Chưa có acc! Gõ /batdau để tạo hồ sơ ngoại hình"})
    tv, cg, lt, lc, cp, hs = p[2], p[3], p[4], p[5], p[6], p[7]
    gt, toc, mat, tp, kc, mau, sm = p[15], p[16], p[17], p[18], p[19], p[20], p[21]

    # Đổi ngoại hình sau này
    if msg.startswith("doingoai"):
        try:
            parts = [x.strip() for x in msg_goc[9:].split("|")]
            gt2, toc2, mat2, tp2, kc2 = parts[0], parts[1], parts[2], parts[3], parts[4]
            lst = list(p); lst[15]=gt2; lst[16]=toc2; lst[17]=mat2; lst[18]=tp2; lst[19]=kc2; save(tuple(lst))
            return jsonify({"message": f"Đã đổi ngoại hình!\n{gt2} | {toc2} | {mat2} | {tp2} | {kc2}\nTốn 50 linh thạch! Gõ /hosocua toi để xem"})
        except: return jsonify({"message": "Gõ: /doingoai Nam/Nữ | Tóc | Mắt | Trang Phục | Khí Chất"})

    if msg in ["hosocua toi", "hosocuatoi", "tl", "hoso"]:
        tang = get_tang(tv, cg)
        return jsonify({"message": f"""===== HỒ SƠ CỦA BẠN =====
👤 Tên: {p[1]} ({gt})
💇 Tóc: {toc} | 👁️ Mắt: {mat}
👘 Trang Phục: {tp}
✨ Khí Chất: {kc}
🌱 Linh Căn: {lc}
📖 Công Pháp: {cp}
⚡ Cảnh Giới: {CANH_GIOI[cg]} tầng {tang}
Tu vi: {tv}/{TU_VI_CAN[cg]}
Thanh tu vi: {thanh(tv, TU_VI_CAN[cg])}
💎 Linh thạch: {lt}
❤️ Máu: {mau} | 💪 Sức Mạnh: {sm}
🏯 Tông Môn: {p[22] if p[22] else 'Chưa có'}
Đổi ngoại hình: /doingoai Nam | Tóc Trắng | Mắt Đỏ | Áo Đen | Lạnh Lùng"""})
    if msg.startswith("tl "):
        return jsonify({"message": "Muốn xem người khác gõ: /xem @người đó"})

    # ============ 2. ĐÁNH QUÁI ============
    if msg in ["danhquai", "danh quai", "quai", "sanquai"]:
        cap = tong_cap(cg, get_tang(tv, cg))
        idx = min(cap // 10, len(QUAI)-1)
        ten_quai, mau_quai, tu_vi_thuong, lt_thuong = QUAI[idx]
        # Sức mạnh của bạn = sức mạnh + tu vi / 100
        sm_ban = sm + tv//100 + random.randint(1,50)
        sm_quai = mau_quai + random.randint(1,50)
        if sm_ban >= sm_quai:
            tv += tu_vi_thuong; lt += lt_thuong; sm_new = sm + 2
            lst = list(p); lst[2]=tv; lst[4]=lt; lst[21]=sm_new; save(tuple(lst))
            return jsonify({"message": f"""⚔️ ĐÃ ĐÁNH BẠI {ten_quai}!
Bạn dùng {sm_ban} sức mạnh đánh thắng quái {sm_quai}!
+{tu_vi_thuong} tu vi
+{lt_thuong} linh thạch
+2 sức mạnh! Sức mạnh hiện tại: {sm_new}
Gõ /danhquai để đánh tiếp!"""})
        else:
            lt2 = max(0, lt-30); lst = list(p); lst[4]=lt2; save(tuple(lst))
            return jsonify({"message": f"""😵 BỊ {ten_quai} ĐÁNH BẠI!
Quái quá mạnh! Quái {sm_quai} vs Bạn {sm_ban}
Mất 30 linh thạch! Còn {lt2}
Mẹo: Đi /tuluyen để tăng tu vi, /bequan để mạnh lên rồi đánh lại!"""})
    if msg == "xemquai":
        txt = "🐲 DANH SÁCH QUÁI:\n"
        for i,(tq, mq, tvt, ltt) in enumerate(QUAI):
            txt += f"{i+1}. {tq} - Thưởng {tvt} tu vi + {ltt} linh thạch\n"
        return jsonify({"message": txt + "\nQuái càng sau càng mạnh! Gõ /danhquai để đánh quái theo cấp của bạn"})

    # ============ 3. TRÒ CHUYỆN VỚI THẦN DÂN / NPC ============
    if msg == "dangian" or msg == "npc" or msg == "thandan":
        return jsonify({"message": """🏘️ THẦN DÂN TRONG LÀNG - Gõ để nói chuyện:
 /noi laovvuong - Lão Vương chủ quán trà
 /noi tieulinh - Tiểu Linh tiểu muội
 /noi thandan - Thần dân dân làng
 /noi laogia - Lão giả bí ẩn
 /noi tiennu - Tiên nữ Bạch Tuyết

VD: /noi tieulinh hello
 /noi laovvuong tu luyen sao?
Nói chuyện nhiều sẽ được tặng quà đó!"""})
    if msg.startswith("noi "):
        parts = msg.split(" ", 2)
        npc_key = parts[1] if len(parts) > 1 else ""
        noi_dung = parts[2] if len(parts) > 2 else ""
        # Map tên viết tắt
        mp = {"laovvuong":"lao vuong","lao vuong":"lao vuong","tieulinh":"tieu linh","tieu linh":"tieu linh","thandan":"than dan","than dan":"than dan","laogia":"lao gia","lao gia":"lao gia","tiennu":"tien nu","tien nu":"tien nu"}
        key = mp.get(npc_key, npc_key)
        # Tìm NPC
        for k, v in NPC.items():
            if k == key or k.replace(" ","") == key.replace(" ",""):
                ten_npc = v["ten"]
                # Trả lời theo từ khóa
                if "tu luyen" in noi_dung or "tu luyen" in msg or "mạnh" in noi_dung or "manh" in noi_dung:
                    tra = "Muốn mạnh thì đi /danhquai, /tuluyen, /bequan đi! Đừng hỏi nữa!"
                elif "tien" in noi_dung or "linh thach" in noi_dung:
                    tra = "Ta có ít linh thạch đây, cho ngươi 20 nè! Gõ /danhquai kiếm thêm đi!"
                    lt += 20; lst = list(p); lst[4]=lt; save(tuple(lst))
                elif "yeu" in noi_dung or "thich" in noi_dung or "cuoi" in noi_dung:
                    tra = "Hihi, ngươi thích ta à? Lên Tiên Vương rồi ta gả cho ngươi!"
                elif "chao" in noi_dung or "hello" in noi_dung or "hi" in noi_dung:
                    tra = f"Chào {p[1]}! Ngươi đẹp quá, {kc} như vậy ai mà không mê!"
                else:
                    tra = random.choice(v["cau"])
                return jsonify({"message": f"{ten_npc} nói:\n\"{tra}\"\n\nGõ /noi {npc_key} [câu của bạn] để nói tiếp\nGõ /dangian để xem tất cả dân làng"})
        return jsonify({"message": "Không có người này! Gõ /dangian để xem danh sách"})

    # ============ CƠ BẢN ============
    if msg in ["huongdan","help"]:
        return jsonify({"message": """📖 HUONG DAN FULL
=== HỒ SƠ ===
/batdau - Tạo hồ sơ ngoại hình
/hosocua toi - Xem hồ sơ mình
/doingoai ... - Đổi ngoại hình

=== TU LUYỆN ===
/tuluyen - Tu luyện
/dotpha - Đột phá
/bequan [giờ] - Bế quan
/xuatquan - Xuất quan

=== ĐÁNH QUÁI ===
/xemquai - Xem danh sách quái
/danhquai - Đánh quái theo cấp

=== THẦN DÂN ===
/dangian - Xem dân làng
/noi [tên] [câu] - Nói chuyện NPC
VD: /noi tieulinh hello

=== TÔNG MÔN ===
/taotong Tên - Tạo tông môn
/vaotong Tên - Vào tông môn
/tongmon - Xem tông môn
/quytong 100 - Quyên góp
/roitong - Rời tông môn

=== KHÁC ===
/daokhoang, /sanyeu, /lixi, /bxh, /shop
"""})
    if "tuluyen" in msg:
        if p[8]: return jsonify({"message": "Đang bế quan!"})
        now = int(time.time())
        if now - p[13] < 10: return jsonify({"message": f"Chờ {10-(now-p[13])}s"})
        tang = int(random.randint(20,60)*hs); tv += tang
        lst = list(p); lst[2]=tv; lst[13]=now; save(tuple(lst))
        return jsonify({"message": f"Tu luyện +{tang} tu vi!\n{thanh(tv, TU_VI_CAN[cg])}"})
    if "dotpha" in msg:
        can = TU_VI_CAN[cg]
        if tv < can: return jsonify({"message": f"Chưa đủ! Cần {can}, bạn có {tv}"})
        if random.randint(1,100) <= 80:
            cg += 1; tv = 0; lst = list(p); lst[2]=tv; lst[3]=cg; lst[21]=sm+5; save(tuple(lst))
            return jsonify({"message": f"ĐỘT PHÁ THÀNH CÔNG! Lên {CANH_GIOI[cg]}! +5 sức mạnh!"})
        else:
            tv = int(tv*0.5); lst = list(p); lst[2]=tv; save(tuple(lst))
            return jsonify({"message": "Đột phá thất bại! Mất 50% tu vi"})
    if msg.startswith("bequan"):
        try: gio = int(msg.split()[1])
        except: gio = 1
        cap_m = tong_cap(cg, get_tang(tv, cg))
        if cap_m < 30 and gio > 8: return jsonify({"message": "Dưới Nguyên Anh tầng 3 chỉ bế quan tối đa 8 giờ!"})
        can_dan = gio//8+1
        if p[12] < can_dan: return jsonify({"message": f"Cần {can_dan} Tích Cốc Đan!"})
        nhan = gio*600*hs; lst = list(p); lst[8]=1; lst[9]=int(time.time()); lst[10]=int(time.time())+gio*3600; lst[11]=int(nhan); lst[12]=p[12]-can_dan; save(tuple(lst))
        return jsonify({"message": f"Đã bế quan {gio} giờ! Nhận {int(nhan)} tu vi"})
    if msg in ["xuatquan"]:
        if not p[8]: return jsonify({"message": "Không đang bế quan!"})
        if int(time.time()) < p[10]: return jsonify({"message": f"Chưa hết giờ! Còn {(p[10]-int(time.time()))//60} phút"})
        tv += p[11]; lst = list(p); lst[2]=tv; lst[8]=0; save(tuple(lst))
        return jsonify({"message": f"Xuất quan! +{p[11]} tu vi!"})
    if msg in ["ngungbequan"]:
        if not p[8]: return jsonify({"message": "Không đang bế quan!"})
        nhan = int(p[11]*0.5); tv += nhan; lst = list(p); lst[2]=tv; lst[8]=0; save(tuple(lst))
        return jsonify({"message": f"Đã ngưng! Nhận 50%: +{nhan} tu vi"})
    if "daokhoang" in msg:
        t = random.randint(20,150); lt += t; lst = list(p); lst[4]=lt; save(tuple(lst))
        return jsonify({"message": f"Đào được {t} linh thạch! Tổng {lt}"})
    if "sanyeu" in msg:
        if random.randint(1,100) <= 70:
            t = random.randint(50,300); lt += t; lst = list(p); lst[4]=lt; save(tuple(lst))
            return jsonify({"message": f"Thắng yêu thú! +{t} linh thạch"})
        else:
            lt = max(0, lt-50); lst = list(p); lst[4]=lt; save(tuple(lst))
            return jsonify({"message": "Bị yêu thú đánh bại! Mất 50 linh thạch"})
    if "lixi" in msg:
        now = int(time.time())
        if now - p[14] < 86400: return jsonify({"message": "Hôm nay nhận rồi!"})
        t = random.randint(100,1000)*3; lt += t; lst = list(p); lst[4]=lt; lst[14]=now; save(tuple(lst))
        return jsonify({"message": f"Lì xì {t} linh thạch!"})
    if msg in ["bxh"]:
        conn = sqlite3.connect(DB); c = conn.cursor(); c.execute("SELECT ten, canh_gioi, tu_vi FROM players ORDER BY canh_gioi DESC, tu_vi DESC LIMIT 10"); rows = c.fetchall(); conn.close()
        txt = "BẢNG XẾP HẠNG:\n" + "".join([f"{i}. {t} - {CANH_GIOI[c2]} ({tv2})\n" for i,(t,c2,tv2) in enumerate(rows,1)])
        return jsonify({"message": txt})
    if msg in ["shop"]: return jsonify({"message": "SHOP:\n- Tích Cốc Đan: 50 linh thạch - /mua tichcoc"})
    if msg.startswith("mua"):
        if "tichcoc" in msg and lt >= 50:
            lt -= 50; lst = list(p); lst[4]=lt; lst[12]=p[12]+1; save(tuple(lst))
            return jsonify({"message": f"Đã mua 1 Tích Cốc Đan! Bạn có {p[12]+1} viên"})
        return jsonify({"message": "Không đủ linh thạch!"})
    # Tông môn
    if msg.startswith("taotong"):
        ten_tong = msg_goc[8:].strip()
        if not ten_tong: return jsonify({"message": "Gõ: /taotong Tên Tông Môn"})
        conn = sqlite3.connect(DB); c = conn.cursor(); c.execute("SELECT * FROM player_tong WHERE user_id=?", (uid,))
        if c.fetchone(): conn.close(); return jsonify({"message": "Bạn đã ở trong tông môn rồi!"})
        c.execute("INSERT INTO tongmon VALUES (?,?,?,?,?)", (ten_tong, p[1], 1, 0, p[1])); c.execute("INSERT INTO player_tong VALUES (?,?,?)", (uid, ten_tong, "Tông Chủ")); conn.commit(); conn.close()
        lst = list(p); lst[22]=ten_tong; save(tuple(lst))
        return jsonify({"message": f"Đã lập tông môn {ten_tong}! Bạn là Tông Chủ!"})
    if msg.startswith("vaotong"):
        ten_tong = msg_goc[8:].strip()
        conn = sqlite3.connect(DB); c = conn.cursor(); c.execute("SELECT * FROM tongmon WHERE ten=?", (ten_tong,)); tm = c.fetchone()
        if not tm: conn.close(); return jsonify({"message": "Không có tông môn này!"})
        c.execute("INSERT INTO player_tong VALUES (?,?,?)", (uid, ten_tong, "Đệ Tử")); conn.commit(); conn.close()
        lst = list(p); lst[22]=ten_tong; save(tuple(lst))
        return jsonify({"message": f"Đã vào tông môn {ten_tong}!"})
    if msg == "tongmon":
        conn = sqlite3.connect(DB); c = conn.cursor(); c.execute("SELECT * FROM player_tong WHERE user_id=?", (uid,)); pt = c.fetchone()
        if not pt: conn.close(); return jsonify({"message": "Chưa vào tông môn!"})
        c.execute("SELECT * FROM tongmon WHERE ten=?", (pt[1],)); tm = c.fetchone(); conn.close()
        return jsonify({"message": f"TÔNG MÔN {tm[0]}\nTông Chủ: {tm[1]}\nCấp: {tm[2]}\nQuỹ: {tm[3]}\nThành viên: {tm[4]}\nChức: {pt[2]}"})
    if msg.startswith("quytong"):
        try: so = int(msg.split()[1])
        except: return jsonify({"message": "Gõ: /quytong 100"})
        if lt < so: return jsonify({"message": "Không đủ linh thạch!"})
        conn = sqlite3.connect(DB); c = conn.cursor(); c.execute("SELECT * FROM player_tong WHERE user_id=?", (uid,)); pt = c.fetchone()
        if not pt: conn.close(); return jsonify({"message": "Chưa vào tông môn!"})
        c.execute("UPDATE tongmon SET quy=quy+? WHERE ten=?", (so, pt[1])); conn.commit(); conn.close()
        lt -= so; lst = list(p); lst[4]=lt; save(tuple(lst))
        return jsonify({"message": f"Đã quyên {so} cho tông môn {pt[1]}!"})
    if msg == "roitong":
        conn = sqlite3.connect(DB); c = conn.cursor(); c.execute("DELETE FROM player_tong WHERE user_id=?", (uid,)); conn.commit(); conn.close()
        lst = list(p); lst[22]=""; save(tuple(lst))
        return jsonify({"message": "Đã rời tông môn!"})
    return jsonify({"message": "Gõ /huongdan để xem lệnh!"})

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 5000)))
