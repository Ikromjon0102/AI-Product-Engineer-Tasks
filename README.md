# 📧 Customer Support Email Agent

**Django + Gmail API + RAG (FAISS) asosida qurilgan oddiy customer support email agent.**  
Loyiha foydalanuvchilarning Gmail xatlarini avtomatik ravishda olish, tahlil qilish va javob yuborishni ko‘rsatib beradi.  

---

## ✨ Features

| Modul | Funksionallik |
|-------|----------------|
| **Client App** | Gmail account’ni connect/disconnect qilish. Bir nechta account DB’da saqlanadi (bitta active account ishlaydi). Oddiy HTML interfeys. |
| **Email Fetching** | Gmail inbox’dan oxirgi 5 ta xat olinadi va avtomatik tasniflanadi. |
| **Categorization** | <ul><li>**Question** → RAG (FAISS + MiniLM) yordamida javob beradi. Javob topilmasa → `UnhandledEmail` (importance=`high`).</li><li>**Refund** → `Order` jadvali orqali tekshiriladi. <ul><li>ID yo‘q → foydalanuvchidan so‘raladi.</li><li>ID mavjud → `refund_requested=True`, javob: *processed in 3 days*.</li><li>ID noto‘g‘ri → “Invalid ID” javobi va `NotFoundRefund` ga log.</li></ul></li><li>**Other** → `UnhandledEmail` ga yoziladi (importance darajasi bilan).</li></ul> |
| **Auto Reply** | Gmail API orqali avtomatik javob yuboradi. Javoblar `SentEmail` jadvalida loglanadi. |

---

## 🛠 Tech Stack

- **Python 3.13**  
- **Django 5**  
- **PostgreSQL**  
- **Gmail API** (OAuth2)  
- **FAISS + SentenceTransformers (MiniLM)** → RAG  

---

## 📂 Project Structure

```
customer-support-email-agent/
│
├── core/
│   ├── models.py        # Order, UnhandledEmail, NotFoundRefund, UserToken, SentEmail
│   ├── views.py         # Gmail connect/disconnect, fetch_emails with classification
│   ├── utils.py         # Helper functions (extract_order_id, send_email)
│   ├── rag.py           # Local RAG (FAISS + MiniLM embeddings)
│   └── templates/       # home.html, emails.html
│
├── customer_support_email_agent/  # Django project config
├── requirements.txt
└── README.md
```

---

## ⚙️ Installation & Setup

1. **Clone repo**
```bash
git clone https://github.com/Ikromjon0102/AI-Product-Engineer-Tasks.git
cd customer-support-email-agent
```

2. **Create virtual environment**
```bash
python -m venv .venv
source .venv/bin/activate   # Linux/Mac
.venv\Scripts\activate      # Windows
```

3. **Install dependencies**
```bash
pip install -r requirements.txt
```

4. **Create `.env` file** (project root)
```
OPENAI_API_KEY=your_api_key   # optional, for extended RAG
GOOGLE_CLIENT_ID=xxx.apps.googleusercontent.com
GOOGLE_CLIENT_SECRET=yyy
```

5. **Run migrations**
```bash
python manage.py migrate
```

6. **Run server**
```bash
python manage.py runserver
```

7. **Open in browser**  
👉 [http://127.0.0.1:8000](http://127.0.0.1:8000)

---


👨‍💻 **Author**: Ikromjon Ergashev  
📧 [ikromjon01021995@gmail.com](mailto:ikromjon01021995@gmail.com)  
