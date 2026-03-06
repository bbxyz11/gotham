# GOTHAM Intelligence Platform

## Deploy na Vercel (3 minuty)

```bash
# 1. Zainstaluj Vercel CLI
npm i -g vercel

# 2. W folderze gotham:
cd gotham
vercel

# 3. (Opcjonalnie) Dodaj klucz Claude API:
vercel env add ANTHROPIC_API_KEY
# Wpisz: sk-ant-...

# 4. Redeploy
vercel --prod
```

Gotowe — otwórz URL od Vercel i GOTHAM działa z live danymi.

## Alternatywa: localhost

```bash
pip install -r requirements.txt
uvicorn api.main:app --reload --port 8000
# Otwórz http://localhost:8000/index.html
```

## Struktura

```
gotham/
├── api/
│   └── main.py          # Backend (Vercel serverless function)
├── public/
│   └── index.html       # Frontend (Palantir-style)
├── vercel.json          # Routing config
├── requirements.txt     # Python deps
└── README.md
```

## Jak działa

1. Frontend wysyła POST /api/analyze z twierdzeniem
2. Backend klasyfikuje typ zagrożenia (13 kategorii)
3. Backend wykrywa kraje/grupy z tekstu (50+ krajów, NATO, BRICS, G7...)
4. Backend odpytuje World Bank API LIVE (bez klucza, darmowe)
5. (Opcjonalnie) Backend wysyła dane do Claude AI po analizę
6. Frontend renderuje pełny raport

## Bez klucza Claude API

Działa — dostajesz tabelę z live danymi, zmianami procentowymi, źródłami.
Z kluczem — pełne raporty: werdykt, dane za/przeciw, brakujący kontekst, implikacje bezpieczeństwa.
