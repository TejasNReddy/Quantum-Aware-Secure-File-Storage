# Quantum-Aware Secure File Storage

A NAS-style file storage and sharing app with encrypted storage, role-based permissions and integrity checks, built to explore post-quantum cryptography concepts.

> **Note:** CRYSTALS-Kyber and CRYSTALS-Dilithium are **simulated** in this project. This is a learning project, not a production-ready security system.

## Features
- File upload and download
- File sharing between users
- Role-based permissions
- Integrity verification
- Encryption with ChaCha20-Poly1305

## Tech stack
Python, Flask, SQLite, ChaCha20-Poly1305, simulated Kyber/Dilithium

## Screenshots
![Login](screenshots/login.png)
![File list](screenshots/files.png)
![Sharing](screenshots/share.png)

## How it works
[Write 3-5 lines: how a file is encrypted on upload, where keys are kept, how sharing and integrity checks work.]

## How to run
> [Edit these commands so they match your repo exactly.]

```bash
git clone https://github.com/TejasNReddy/Quantum-Aware-Secure-File-Storage.git
cd Quantum-Aware-Secure-File-Storage
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
copy .env.example .env      # then put your own values in .env
python app.py
```

## Limitations
- Kyber/Dilithium are simulated, not real implementations
- [Add anything else honest, e.g. no HTTPS in local mode]

## Author
Tejas N Reddy | [LinkedIn](https://www.linkedin.com/in/tejas-n-reddy/)
