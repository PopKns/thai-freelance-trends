# Thai Freelance Market Trends (2019–2026)

![CI](https://github.com/PopKns/thai-freelance-trends/actions/workflows/ci.yml/badge.svg)

🔗 **Live dashboard:** https://thai-freelance-trends-dvynwtjqmevbmtt7xfnudg.streamlit.app/

ตลาดฟรีแลนซ์ไทยเปลี่ยนไปยังไงในรอบหลายปี — งานหมวดไหน**โต**, หมวดไหน**หด** (โดยเฉพาะหลัง
generative AI เข้ามา) — สร้างใหม่จาก **Internet Archive (Wayback Machine)** เพราะหน้า gig ของ
Fastwork *ไม่มีวันที่สร้าง* ให้ดูตรงๆ

> โปรเจกต์พี่น้องของ [thai-freelance-market-analysis](https://github.com/PopKns/thai-freelance-market-analysis)
> (วิเคราะห์ตลาด ณ ปัจจุบัน) — ตัวนี้เพิ่ม **มิติเวลา** เข้าไป

## ผลลัพธ์ย่อ (2019 → 2025)

จาก **56,166 gig** — งานดิจิทัลที่ AI ทำแทนได้หดส่วนแบ่งทั้งแผง, งานที่ต้องมีตัวตน/ตัดสินใจเฉพาะโต:

- 📉 **หด:** การตลาด −8.9pp (slope −1.15/ปี, R²=0.85), เว็บ/โปรแกรมมิ่ง −6.5pp, ออกแบบกราฟิก −4.8pp, ภาพ/เสียง −3.8pp
- 📈 **โต:** ธุรกิจ/ที่ปรึกษา +4.4pp (R²=0.86), เขียน/แปล, สถาปัตย์ (ไลฟ์สไตล์ +15.8pp แต่ผันผวน — ดู caveat)
- 🤖 **หลัง AI (2023):** 4 หมวดดิจิทัลหดพร้อมกัน −3.4 ถึง −4.4pp

![category movers](./docs/figures/category_movers.png)

> รายละเอียด + กราฟทั้งหมด + ข้อควรระวัง → **[`FINDINGS.md`](./FINDINGS.md)**

## ปัญหา & ไอเดีย

หน้า gig ของ Fastwork (`__NEXT_DATA__`) **ไม่มี field วันที่สร้าง/เผยแพร่เลย** → snapshot
ชุดเดียวบอกแนวโน้มย้อนหลังไม่ได้ แต่ **Wayback Machine** เก็บหน้า gig (`/user/<name>/<slug>-<id>`)
ไว้ **~96,000 หน้า** ช่วงปี 2019–2026 เราดึง URL + **เวลาที่ถูก archive ครั้งแรก** ของแต่ละ gig
มาแยกหมวด (จาก slug ใน URL) → ประกอบเป็น "ส่วนแบ่งของแต่ละหมวดในแต่ละปี"

```
Wayback CDX ──▶ collect_cdx.py ──▶ parse.py ──▶ categories.py ──▶ trends.py ──▶ viz.py
(96k captures)  ดึง+cache+paginate   URL→(slug,ปี)  slug→13 หมวด    share/slope/era   charts
```

## ⚠️ Methodology & caveats (อ่านก่อนเชื่อตัวเลข)

โปรเจกต์นี้ตั้งใจ**พูดข้อจำกัดให้ชัด** เพราะ data source มี bias ที่ต้องจัดการ:

1. **"ปีที่ archive" ≠ "ปีที่สร้าง gig"** — มันคือปีที่ Wayback *เห็นหน้านั้นครั้งแรก* = proxy ของ
   "gig นี้มีตัวตน/ถูกเห็นตอนนั้น" ไม่ใช่วันสร้างจริง
2. **จำนวน capture ต่อปีไม่เท่ากัน** (บางปี ~10k บางปี ~46k เพราะ Wayback crawl ไม่สม่ำเสมอ) →
   **ห้ามเทียบจำนวนดิบข้ามปี** เราจึงรายงานเป็น **ส่วนแบ่ง % ภายในปีนั้น** ซึ่ง normalize bias นี้ออก
   → *เชื่อ "สัดส่วน" ไม่ใช่ "จำนวน"*
3. **AI signal เป็น heuristic จาก slug** — CDX ให้แค่ URL ไม่ให้ title งานที่ใช้ AI แต่อยู่ใต้ slug
   ทั่วไป (เช่น `logo-design`) จะถูกนับไม่ครบ → ใช้ดูทิศทาง ไม่ใช่ตัวเลขสัมบูรณ์
   (cross-check กับ snapshot ปัจจุบันใน repo พี่น้อง)

## เริ่มใช้งาน

```bash
pip install -r requirements.txt

python src/collect_cdx.py --limit 5000   # ดึงตัวอย่างเร็วๆ (หรือไม่ใส่ --limit = ดึงครบ ~96k)
python src/parse.py                       # -> data/gig_history.parquet (anonymized)
python src/trends.py                      # ส่วนแบ่งหมวด/ปี + slope/R² + before-after AI + AI signal
python src/viz.py                         # -> docs/figures/*.png

streamlit run dashboard/app.py            # dashboard 4 แท็บ (interactive)
```

📓 รายงานแบบอ่านได้เลย (charts ฝังในตัว): [`notebooks/report.ipynb`](./notebooks/report.ipynb)

`categories.py` ม้วน subcategory slug → 13 หมวดใหญ่ (จาก `category_map.json`, ~98% coverage);
`build_category_map.py` สร้าง map ใหม่ได้จาก taxonomy ของ repo พี่น้อง

## การพัฒนา

```bash
pip install -r requirements-dev.txt
ruff check src/ tests/
python -m pytest tests/ -q       # offline ล้วน (synthetic fixtures), รันใน CI ทุก push
```

## จริยธรรม & การปฏิบัติตามกติกา

- **ไม่ scrape Fastwork ซ้ำ** — ใช้ข้อมูลที่ Internet Archive เก็บไว้แล้วผ่าน CDX API สาธารณะ
  (rate-limited, มี custom UA)
- **ไม่เก็บ PII** — URL ดิบมี username ของ seller; `parse.py` **ทิ้ง username ทันที** เก็บแค่
  หมวด (slug) + gig id + วันที่ → output ไม่มีตัวตนบุคคล. CDX ดิบถูก git-ignore
- เผยแพร่เฉพาะ **สถิติแบบ aggregate** (ส่วนแบ่งหมวดตามเวลา) ไม่ republish เนื้อหา gig
- งานวิจัย/เพื่อการศึกษาเชิง portfolio — ไม่เกี่ยวข้อง/ไม่ได้รับการรับรองจาก Fastwork หรือ Internet Archive

## License

โค้ดเผยแพร่ภายใต้ [MIT License](./LICENSE) — ข้อมูลเป็น aggregate/anonymized ตามหัวข้อจริยธรรม
