# İkinci El / Kullanım Ömrü Dolan Elektronik Cihaz Değerlendirme Karar Destek Sistemi (KDS)

Akademik **Karar Destek Sistemleri (KDS)** dersi kapsamında geliştirilmiş, **AHP + TOPSIS** tabanlı web uygulaması.

Kullanıcının manuel olarak girdiği elektronik cihaz bilgileri ve kriter önem tercihleri doğrultusunda beş değerlendirme alternatifini matematiksel olarak karşılaştırır, en uygun seçenekleri gerekçeleriyle sıralar ve nihai kararı kullanıcıya bırakır.

## Değerlendirme Alternatifleri
1. **Direkt satış**
2. **Tamir edip satış**
3. **Parça olarak satış**
4. **Bağış**
5. **E-atık geri dönüşümü**

## Değerlendirme Kriterleri
- **Net ekonomik kazanç** (Fayda)
- **Tamir riski ve süresi** (Maliyet)
- **Çevresel fayda** (Fayda)
- **Sosyal fayda** (Fayda)

## Teknolojiler
- **Frontend:** React 18 (Vite), React Router, Tailwind CSS, Recharts
- **Backend:** Python Flask, NumPy, Pandas
- **Veritabanı:** SQLite (`backend/kds.db`, ilk çalıştırmada otomatik oluşturulur ve demo verileri eklenir)
- **Karar Yöntemleri:** AHP (özvektör + Saaty CR tutarlılık kontrolü) ve TOPSIS

## Proje Yapısı
```text
kds-final-projesi/
├── backend/
│   ├── app.py              # Flask REST API uç noktaları
│   ├── ahp.py              # AHP matris, ağırlık, lambda_max, CI ve CR hesapları
│   ├── topsis.py           # TOPSIS normalizasyon, ideal uzaklık ve yakınlık puanları
│   ├── decision.py         # Alternatif kriter hesapları, uygunluk kuralları ve gerekçeler
│   ├── database.py         # SQLite şeması ve demo cihaz kayıtları
│   ├── requirements.txt    # Python bağımlılıkları
│   └── tests/
│       └── test_kds.py     # AHP, TOPSIS, kurallar ve uçtan uca API testleri
├── frontend/
│   ├── src/
│   │   ├── api.js          # Backend API istemcisi
│   │   ├── App.jsx         # Sidebar ve sayfa yönlendirmeleri
│   │   ├── components/     # Ortak arayüz bileşenleri
│   │   └── pages/          # Dashboard, Cihazlarım, Yeni Cihaz, Karar Analizi, Sonuçlar, Rapor
│   ├── package.json
│   └── vite.config.js
├── .gitignore
└── README.md
```

## Kurulum ve Çalıştırma

### Gereksinimler
- **Python 3.10+**
- **Node.js 18+** ve **npm**

### 1. Projeyi Klonlayın
```bash
git clone https://github.com/ilaydgiriskn/kds-final-projesi.git
cd kds-final-projesi
```

### 2. Backend'i Başlatın
```bash
cd backend
python -m venv .venv
# Windows PowerShell:
.venv\Scripts\Activate.ps1
# macOS / Linux:
# source .venv/bin/activate

pip install -r requirements.txt
python app.py
```
Backend `http://127.0.0.1:5000` adresinde çalışır. İlk açılışta `backend/kds.db` otomatik oluşturulur ve örnek cihazlar yüklenir.

### 3. Frontend'i Başlatın (Yeni bir terminalde)
```bash
cd frontend
npm install
npm run dev
```
Arayüz `http://localhost:5173` adresinde açılır (`/api` istekleri Vite proxy ile `127.0.0.1:5000`'e yönlendirilir).

### Tek Sunucu ile Çalıştırma (Production Build)
```bash
cd frontend
npm install
npm run build
cd ../backend
python app.py
```
Build alındıktan sonra `http://127.0.0.1:5000` adresi hem API'yi hem de arayüzü sunar.

## Testleri Çalıştırma
```bash
cd backend
python -m pytest -q
```

## Temel API Uç Noktaları
| Yöntem | Uç Nokta | Açıklama |
| --- | --- | --- |
| `GET` | `/api/dashboard` | Özet istatistikler, karar dağılımı ve son analizler |
| `GET` / `POST` | `/api/devices` | Cihaz listesi / yeni cihaz ekleme |
| `GET` / `PUT` / `DELETE` | `/api/devices/:id` | Cihaz detay, güncelleme ve silme |
| `GET` / `PUT` | `/api/ahp` | Kayıtlı AHP karşılaştırmaları ve ağırlıkları |
| `POST` | `/api/ahp/calculate` | Anlık AHP ağırlık ve tutarlılık oranı (CR) hesabı |
| `GET` / `POST` | `/api/analyses` | Analiz geçmişi / yeni AHP+TOPSIS analizi çalıştırma |
| `POST` | `/api/analyses/:id/decision` | Kullanıcının nihai kararını kaydetme |
| `GET` | `/api/analyses/:id/report` | Karar raporu verisi |

## Ekip İçi Geliştirme (Katkı Rehberi)
Proje üzerinde birlikte çalışırken çakışmaları önlemek için:
1. Çalışmaya başlamadan önce güncel kodu çekin:
   ```bash
   git pull origin main
   ```
2. Kendi göreviniz için yeni bir dal (branch) açın:
   ```bash
   git checkout -b ozellik/yapilan-is
   ```
3. Değişiklikleri yapıp testleri çalıştırın (`pytest` ve `npm run build`).
4. Commit atıp kendi dalınızı gönderin ve GitHub üzerinden Pull Request açın:
   ```bash
   git add .
   git commit -m "Kısa ve açıklayıcı özet"
   git push -u origin ozellik/yapilan-is
   ```

> **Not:** `backend/kds.db`, `frontend/node_modules/` ve `frontend/dist/` dosyaları `.gitignore` içindedir; repoya gönderilmez.

## Yöntem ve Kurallar Özeti
- **AHP:** 4 kriter için Saaty (1–9) ölçeğinde ikili karşılaştırma matrisi kurulur. Ağırlıklar temel özvektörden hesaplanır, `CR = CI / RI` kontrol edilir. `CR > 0,10` olduğunda kullanıcı uyarılır.
- **TOPSIS:** Vektör normalizasyonu → ağırlıklı matris → ideal (`A+`) ve negatif ideal (`A-`) çözümler → Öklid uzaklıkları (`D+`, `D-`) → yakınlık puanı `C = D- / (D+ + D-)`.
- **Uygunluk Kuralları (`backend/decision.py`):**
  - Güvenlik riski taşıyan cihazlar direkt satışa ve bağışa alınmaz.
  - Çalışmayan cihazlar direkt satışa alınmaz.
  - Orta ve üzeri arızalı, donanım puanı 3'ün altında veya 10 yaşından büyük cihazlar bağışa alınmaz.
  - Arızasız cihazlarda tamir seçeneği değerlendirilmez; tamir maliyeti satış gelirini aşarsa tamir elenir.
- **Varsayımlar:** Komisyon (%8), ek tamir gideri (%10), parça oranları ve geri dönüşüm bedelleri sonuç ve rapor ekranlarında açıkça listelenir; rastgele değer üretilmez.
