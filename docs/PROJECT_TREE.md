```text
AI_MedGuard_V2/
├── client/                         Flutter starter retained (legacy / inactive)
│   ├── lib/main.dart
│   ├── lib/screens/medicine_check_screen.dart
│   ├── test/widget_test.dart
│   └── pubspec.yaml
├── server/                         Active Streamlit standalone application
│   ├── app/
│   │   ├── integrations/            FastRouter, free web search, medical sources
│   │   ├── routes/                   Medicine combination agent and PostgreSQL cache
│   │   ├── main.py                   Streamlit dashboard entry point
│   │   ├── settings.py               PostgreSQL engine and configuration
│   │   └── medguard_logo.png         Official logo
│   ├── .env.example
│   └── requirements.txt
├── SETUP_MEDGUARD.bat              First-time setup\n├── START_MEDGUARD.bat              Localhost launcher\n├── CHECK_MEDGUARD.bat              Local checks\n├── docs/
└── README.md
```
