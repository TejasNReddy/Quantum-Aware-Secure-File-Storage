# 5. IMPLEMENTATION

The implementation phase is the stage where all design plans, modules, and configurations are put into action. It transforms the theoretical architecture into a functional, working system that can encrypt, store, share, and manage files securely. For **Quantum File Cryptography**, implementation involves setting up the environment, configuring cryptographic modules, building the database schema, and deploying the web application.

The implementation approach follows the principles of the Software Development Life Cycle (SDLC), focusing on modular integration, incremental testing, and iterative improvement. The primary goal is to ensure each component — from cryptographic operations to web interface — functions seamlessly within the larger ecosystem.

---

## 5.1 IMPLEMENTATION OVERVIEW

The implementation of Quantum File Cryptography can be divided into six major phases:

1. Environment Setup
2. Cryptographic Module Configuration
3. Database Initialization
4. Module Implementation
5. System Integration and Testing
6. Deployment and Monitoring

Each of these phases is carefully planned to ensure smooth interoperability between the cryptographic engines, database, file storage, and web interface.

---

## 5.2 ENVIRONMENT SETUP

The environment setup prepares the foundation upon which the system runs. Since Quantum File Cryptography relies on Python-based cryptographic libraries and a Flask web server, proper configuration of the development environment is essential.

### Steps:

1. **Install Python 3.10+:**
   - Download and install Python from python.org.
   - Verify installation:
   ```
   python --version
   ```

2. **Create Project Directory:**
   ```
   mkdir Quantum_File_Cryptography
   cd Quantum_File_Cryptography
   ```

3. **Install Dependencies:**
   ```
   pip install flask cryptography pqcrypto shortuuid werkzeug
   ```
   - `flask` — Web framework
   - `cryptography` — ChaCha20-Poly1305 and SHA3-256
   - `pqcrypto` — Post-quantum cryptographic primitives
   - `shortuuid` — Compact unique token generation
   - `werkzeug` — Password hashing utilities

4. **Initialize Cryptographic Keys:**
   On first run, the system automatically generates:
   - Kyber public/private key pair (`users/keys/public/kyber.pub`, `users/keys/private/kyber.priv`)
   - Dilithium signing key pair (`users/keys/public/dilithium.pub`, `users/keys/private/dilithium.priv`)

5. **Create Storage Directories:**
   Automatically created by `config.py`:
   - `storage/encrypted/` — Encrypted file storage
   - `users/keys/public/` — Public keys
   - `users/keys/private/` — Private keys

6. **Initialize Database:**
   On first call to `get_db()`, SQLite automatically creates:
   - `storage/metadata.db` with all 9 tables
   - WAL journaling mode enabled
   - Schema migrations applied

7. **Run the Application:**
   ```
   python app.py
   ```
   - Access at `http://127.0.0.1:5000`
   - Flask development server starts with debug mode enabled

---

## 5.3 SCREENSHOTS

### 5.3.1 Frontend Pages

#### 5.3.1.1 Login Page
(Screenshot: Login page with "Quantum Encrypt" branding, username/password fields, Sign In button, Sign Up and Forgot Password links)

#### 5.3.1.2 Registration Page
(Screenshot: User registration form with username, email, phone, password, gender, and date of birth fields)

#### 5.3.1.3 Dashboard — My Storage
(Screenshot: Dashboard showing file and folder cards in grid layout with context menus for download, preview, share, and delete)

#### 5.3.1.4 Dashboard — Shared With You
(Screenshot: Section showing files and folders shared by other users with owner attribution)

#### 5.3.1.5 Upload Center
(Screenshot: Drag-and-drop upload zone with "Select Files" and "Select Folder" toggle buttons, file list preview)

#### 5.3.1.6 Share Modal — People Tab
(Screenshot: Modal showing "Add people" input field and "Share with Group" dropdown with role selection)

#### 5.3.1.7 Share Modal — Public Link Tab
(Screenshot: Modal showing generated public link with copy-to-clipboard button and revoke option)

#### 5.3.1.8 Share Modal — Who Has Access Tab
(Screenshot: Modal showing permission table with user/group entries and revoke buttons)

#### 5.3.1.9 File Request Page
(Screenshot: Page showing sent requests tracking table and incoming requests with file upload fulfillment interface)

#### 5.3.1.10 Groups Management Page
(Screenshot: Group creation form, member addition interface, and group listing)

#### 5.3.1.11 Account Page
(Screenshot: User account details page showing username, email, phone, gender, and date of birth)

#### 5.3.1.12 Public File View
(Screenshot: Public access page showing file name, owner, and download button accessible via token URL)

#### 5.3.1.13 Forgot Password Page
(Screenshot: Password recovery form with username, date of birth, phone verification, and new password field)
