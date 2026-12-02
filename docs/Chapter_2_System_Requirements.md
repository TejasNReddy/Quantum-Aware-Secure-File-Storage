# 2. SYSTEM REQUIREMENTS

A successful system implementation depends on clearly defined requirements that guide development, integration, and deployment. The system requirements define the essential components needed to design, build, and operate **Quantum File Cryptography (Quantum-Safe Encrypted File Storage and Sharing System)**.

These requirements are broadly categorized into hardware specifications, software specifications, and a tools survey, each crucial for ensuring the stability, performance, and security of the solution.

---

## 2.1 HARDWARE SPECIFICATION

Since Quantum File Cryptography is a self-hosted web application with cryptographic processing, it requires moderate hardware resources for optimal performance. The following specifications represent the baseline and recommended configurations:

### Minimum Hardware Requirements

| Component       | Specification                                           |
|-----------------|---------------------------------------------------------|
| Processor       | Intel Core i3 / AMD Ryzen 3 or equivalent               |
| RAM             | 4 GB                                                    |
| Storage         | 20 GB available space                                   |
| Network         | Stable internet connection (minimum 5 Mbps)             |
| Input/Output    | Keyboard and display for web-based interaction           |

### Recommended Hardware Requirements

| Component       | Specification                                           |
|-----------------|---------------------------------------------------------|
| Processor       | Intel Core i5 / AMD Ryzen 5 or higher                   |
| RAM             | 8 GB or more                                            |
| Storage         | 100 GB SSD                                              |
| Network         | Broadband connection (10 Mbps or higher)                |
| GPU (Optional)  | Not required (cryptographic operations are CPU-based)    |

The application runs locally as a Flask development server or can be deployed on a private server or cloud VM (e.g., AWS EC2, Google Cloud Compute). The lightweight nature of SQLite and Flask allows the system to scale based on available hardware resources.

---

## 2.2 SOFTWARE SPECIFICATIONS

The system utilizes a combination of software libraries, frameworks, and cryptographic modules to enable quantum-safe encryption, file management, and user authentication.

### Operating System
- **Ubuntu 22.04 LTS / Windows 10 or above / macOS Monterey**
  Chosen for stability and compatibility with Python, Flask, and cryptographic libraries.

### Core Software Components

| Software                    | Description                                                                  |
|-----------------------------|------------------------------------------------------------------------------|
| Python (v3.10 or higher)    | Primary programming language for backend logic and cryptographic operations.  |
| Flask                       | Lightweight Python web framework for routing, templating, and sessions.       |
| SQLite3                     | Embedded relational database for user, file, and permission metadata.         |
| cryptography (Python lib)   | ChaCha20-Poly1305 authenticated encryption and SHA3-256 hashing primitives.   |
| pqcrypto                    | Post-quantum cryptographic library (Kyber KEM, Dilithium signatures).         |
| Werkzeug                    | WSGI utility library for secure password hashing (PBKDF2) and HTTP utilities. |
| shortuuid                   | Generates compact, unique tokens for public sharing links.                    |
| Jinja2                      | Template engine (bundled with Flask) for rendering dynamic HTML pages.         |
| pip                         | Python package manager for installing dependencies.                           |

### Database and Data Storage
- **SQLite** (used as the embedded relational database for metadata).
- **File system storage** for encrypted file blobs, nonces, keys, and signatures.
- Optional migration to **PostgreSQL** for large-scale multi-user deployments.

### Programming Languages
- **Python** for backend logic, cryptographic operations, and API routes.
- **HTML / CSS / JavaScript** for frontend templates and user interface.

---

## 2.3 TOOLS SURVEY

This section presents a detailed overview of all technologies and cryptographic primitives used in the Quantum File Cryptography project — their role, importance, and advantages.

### 2.3.1 CRYSTALS-KYBER (KEY ENCAPSULATION MECHANISM)

**Description:**
CRYSTALS-Kyber is a lattice-based key encapsulation mechanism (KEM) selected by NIST as the standard for post-quantum key exchange. It provides IND-CCA2 security and is designed to be resistant to attacks from both classical and quantum computers.

**Use in Quantum File Cryptography:**
The system uses Kyber to securely encapsulate symmetric encryption keys during file upload:
- Generates a public-private key pair during system initialization.
- During file upload, encapsulates a random 32-byte symmetric key using the public key.
- The resulting ciphertext (encapsulated key) is stored alongside the encrypted file.
- During download, the private key decapsulates the ciphertext to recover the symmetric key.
- Ensures that even if encrypted files are intercepted, the symmetric key cannot be recovered without the private key.

### 2.3.2 CRYSTALS-DILITHIUM (DIGITAL SIGNATURES)

**Description:**
CRYSTALS-Dilithium is a lattice-based digital signature scheme selected by NIST as the primary standard for post-quantum digital signatures. It provides strong EUF-CMA (Existential Unforgeability under Chosen Message Attack) security.

**Use in Quantum File Cryptography:**
The system uses Dilithium to sign encrypted files for integrity verification:
- Generates a signing key pair during system initialization.
- After encrypting a file, the system signs the ciphertext using the private signing key.
- The signature is stored alongside the encrypted file (.sig extension).
- During download or verification, the signature can be validated against the public key.
- Ensures tamper detection — any modification to the encrypted file invalidates the signature.

### 2.3.3 ChaCha20-Poly1305 (AUTHENTICATED ENCRYPTION)

**Description:**
ChaCha20-Poly1305 is a high-performance authenticated encryption with associated data (AEAD) algorithm. It combines the ChaCha20 stream cipher with the Poly1305 message authentication code (MAC). It is widely regarded as a modern alternative to AES-GCM, offering superior performance on platforms without hardware AES acceleration.

**Use in Quantum File Cryptography:**
- Encrypts file contents using a 32-byte symmetric key (derived via Kyber KEM).
- Generates a random 12-byte nonce for each encryption operation.
- Produces authenticated ciphertext that detects any tampering.
- The nonce is stored as a separate file (.nonce extension) for decryption.
- Provides confidentiality and integrity in a single cryptographic operation.

### 2.3.4 SHA3-256 (SECURE HASH ALGORITHM 3)

**Description:**
SHA3-256 is a member of the SHA-3 family of cryptographic hash functions, standardized by NIST. Unlike SHA-2, SHA-3 is based on the Keccak sponge construction, providing resistance to length extension attacks and quantum preimage attacks.

**Use in Quantum File Cryptography:**
- Used for key derivation in the Dilithium signature key generation.
- Provides integrity hashing for internal cryptographic operations.
- Ensures quantum-safe hashing — SHA3-256 offers 128-bit quantum security against Grover's algorithm.

### 2.3.5 FLASK (WEB FRAMEWORK)

**Description:**
Flask is a lightweight, WSGI-based Python web framework. It provides routing, request handling, session management, and template rendering through Jinja2. Flask's minimalist design allows developers to build web applications with full control over architecture.

**Use in Quantum File Cryptography:**
- Serves as the core web application framework.
- Handles all HTTP routes (login, register, upload, download, share, etc.).
- Manages user sessions with secure cookie-based authentication.
- Renders dynamic HTML templates using Jinja2.
- Processes file uploads via multipart form data.
- Serves decrypted files for download and preview.

### 2.3.6 SQLite

**Description:**
SQLite is a self-contained, serverless, zero-configuration relational database engine. It stores data in a single file and requires no separate database server process, making it ideal for embedded and lightweight applications.

**Use in Quantum File Cryptography:**
- Stores all metadata: users, files, folders, permissions, groups, public links, and file requests.
- Uses WAL (Write-Ahead Logging) journaling mode for improved concurrent access.
- Supports database migrations for schema evolution.
- Provides ACID-compliant transactions for data consistency.

### 2.3.7 HTML

Hypertext Markup Language is the standard markup language for creating web pages. HTML defines the structure and semantics of web content, forming the foundation upon which CSS and JavaScript are layered to create interactive and visually appealing user interfaces.

HTML is the backbone of the Quantum File Cryptography frontend, providing the structural elements for all pages — login, registration, dashboard, file upload, sharing modals, and public access views. The project uses HTML5 semantic elements for accessibility and SEO.

### 2.3.8 CSS

CSS (Cascading Style Sheets) is a stylesheet language used to describe the presentation of HTML documents. CSS controls layout, colors, typography, spacing, and responsive design.

**Features of CSS used in this project:**
- Custom properties (CSS variables) for theming and consistent styling.
- Media queries for responsive design across devices.
- Flexbox and Grid layouts for dashboard and file card arrangements.
- Transitions and hover effects for interactive UI elements.
- Modular CSS files (login.css, dashboard.css, sidebar.css, upload.css, etc.) for maintainability.

### 2.3.9 JAVASCRIPT

JavaScript is a versatile programming language primarily used for creating dynamic and interactive web content. In this project, JavaScript handles client-side interactions including:

- Modal dialogs for sharing, confirmation, and access management.
- Dynamic file list previews during drag-and-drop upload.
- AJAX/Fetch API calls for asynchronous sharing, permission management, and public link operations.
- Toast notifications for user feedback.
- Menu toggles, tab switching, and form validation.
- Clipboard operations for copying public share links.

JavaScript is essential for delivering a responsive, single-page-like experience within the multi-page Flask application, enabling users to manage files and permissions without full page reloads.
