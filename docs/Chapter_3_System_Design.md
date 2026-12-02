# 3. SYSTEM DESIGN

System design represents the architectural blueprint of the Quantum File Cryptography project. It defines the flow of data, interconnections between modules, and the logical framework required for seamless integration of cryptographic operations and file management. The purpose of this phase is to convert the functional and non-functional requirements into structured modules, ensuring security, scalability, modularity, and maintainability.

The Quantum File Cryptography system follows a **layered modular design**, where each module functions as an independent component. The Flask application acts as the central controller that coordinates communication between all submodules — cryptographic engines, database operations, file I/O, and template rendering.

---

## 3.1 MODULES

The system consists of several major modules that collectively deliver quantum-safe file management capabilities. Each module is autonomous, reusable, and communicates via standardized function calls and data structures.

### 3.1.1 AUTHENTICATION MODULE

- The module handles user registration, login, logout, and password recovery.
- Implements secure password hashing using Werkzeug's PBKDF2 algorithm.
- Manages Flask sessions with secure cookie-based authentication.
- Provides forgot-password workflow using username, DOB, and phone verification.

**Functions:**
- User registration with validation.
- Login with hash-based password verification.
- Session creation and destruction.
- Password reset via identity verification.

### 3.1.2 CRYPTOGRAPHIC ENGINE MODULE

- Core security layer implementing all cryptographic operations.
- Sub-modules: Kyber (KEM), Dilithium (Signatures), Symmetric (ChaCha20), Hash (SHA3-256).
- Generates system-wide key pairs during initialization.
- Performs key encapsulation, encryption, signing, decapsulation, and decryption.

**Functions:**
- Key pair generation (Kyber and Dilithium).
- Key encapsulation and decapsulation (Kyber KEM).
- Symmetric encryption and decryption (ChaCha20-Poly1305).
- Digital signature generation and verification (Dilithium).
- SHA3-256 hashing for key derivation.

### 3.1.3 FILE MANAGEMENT MODULE

- Handles file upload, download, preview, and deletion workflows.
- Supports multi-file upload with automatic folder structure preservation.
- Implements drag-and-drop upload interface.
- Manages encrypted file storage (ciphertext, nonce, key, signature as separate files).

**Functions:**
- File upload with automatic encryption and signing.
- File download with decryption and decapsulation.
- File preview for supported formats (images, PDFs, text).
- File deletion with cascading cleanup of permissions and physical files.

### 3.1.4 FOLDER MANAGEMENT MODULE

- Provides hierarchical folder structure with nested subfolders.
- Supports folder creation, navigation, and deletion.
- Implements folder download as ZIP with recursive decryption.
- Cascading delete removes all contained files, subfolders, and associated permissions.

**Functions:**
- Folder creation with parent-child relationships.
- Hierarchical navigation with breadcrumb ("Back" button).
- Recursive ZIP download with on-the-fly decryption.
- Cascading folder deletion.

### 3.1.5 ACCESS CONTROL MODULE

- Implements Role-Based Access Control (RBAC) with four roles: owner, editor, commenter, and viewer.
- Supports both file-level and folder-level permissions.
- Implements permission inheritance — files inherit folder permissions.
- Recursive folder access checks traverse the parent hierarchy.

**Functions:**
- Permission checking (has_access, has_folder_access).
- Role determination (get_file_role, get_folder_role).
- Permission granting and revocation (per user and per group).
- Group-based permission resolution via group membership lookup.

### 3.1.6 SHARING MODULE

- Enables file and folder sharing via three mechanisms:
  1. **User-level sharing** (direct username-based sharing with role assignment).
  2. **Group-level sharing** (share with all members of a group simultaneously).
  3. **Public link sharing** (generate unique tokens for external access).
- Manages public link creation, revocation, and token-based access.

**Functions:**
- Share with individual users with role assignment.
- Share with groups.
- Generate and revoke public access links.
- Public file/folder view and download via token.

### 3.1.7 FILE REQUEST MODULE

- Allows users to request files from other users with specified constraints.
- Supports file size limits per request.
- Tracks request status (PENDING, FULFILLED).
- Automatically shares the uploaded file with the requester upon fulfillment.

**Functions:**
- Create file request with target user, description, and size limit.
- View incoming and sent requests.
- Fulfill request with file upload (auto-encrypted and shared).
- Status tracking and audit trail.

### 3.1.8 GROUP MANAGEMENT MODULE

- Provides group creation and member management.
- Groups can be used for batch sharing of files and folders.
- Simplifies permission management for teams and organizations.

**Functions:**
- Group creation.
- Add members to groups.
- List groups and members.
- API endpoint for dynamic group loading in share modals.

---

## 3.2 USE CASE DIAGRAMS

### 3.2.1 USE CASE AND ARCHITECTURE DIAGRAMS

Refer to the `ER_Diagrams/` directory for visual diagrams:

- **Use_Case.drawio** — Overall Use Case Diagram showing all actors and system interactions.
- **DFD_Level_0.drawio** — Level 0 Data Flow Diagram (Context Diagram) showing system boundaries.
- **DFD_Level_1.drawio** — Level 1 Data Flow Diagram showing internal process decomposition.
- **ER_Diagram.drawio** — Entity Relationship Diagram showing database schema relationships.

---

## 3.3 DATABASE DESIGN

Quantum File Cryptography uses SQLite as its embedded relational database. The database stores all metadata required for user management, file tracking, permission enforcement, and sharing workflows.

### 3.3.1 USERS TABLE

| Field         | Type    | Description                            |
|---------------|---------|----------------------------------------|
| id            | INTEGER | Primary key (auto-increment)           |
| username      | TEXT    | Unique username (stored uppercase)     |
| email         | TEXT    | Unique email address                   |
| phone         | TEXT    | Contact phone number                   |
| password_hash | TEXT    | PBKDF2-hashed password                 |
| gender        | TEXT    | User's gender                          |
| dob           | DATE    | Date of birth (used for password reset)|

### 3.3.2 FILES TABLE

| Field       | Type    | Description                               |
|-------------|---------|-------------------------------------------|
| id          | INTEGER | Primary key (auto-increment)              |
| filename    | TEXT    | Original file name                        |
| stored_name | TEXT    | Encrypted file name on disk (.enc)        |
| owner       | TEXT    | Username of file owner                    |
| folder_id   | INTEGER | Parent folder ID (NULL if root)           |

### 3.3.3 FOLDERS TABLE

| Field     | Type    | Description                                |
|-----------|---------|--------------------------------------------|
| id        | INTEGER | Primary key (auto-increment)               |
| name      | TEXT    | Folder name                                |
| parent_id | INTEGER | Parent folder ID (NULL if root)            |
| owner     | TEXT    | Username of folder owner                   |

### 3.3.4 FILE_PERMISSIONS TABLE

| Field       | Type    | Description                               |
|-------------|---------|-------------------------------------------|
| stored_name | TEXT    | Reference to encrypted file               |
| username    | TEXT    | Granted user (NULL if group-based)        |
| group_id    | INTEGER | Granted group (NULL if user-based)        |
| role        | TEXT    | Permission role (viewer/editor/commenter) |

### 3.3.5 FOLDER_PERMISSIONS TABLE

| Field     | Type    | Description                                 |
|-----------|---------|---------------------------------------------|
| folder_id | INTEGER | Reference to folder                         |
| username  | TEXT    | Granted user (NULL if group-based)          |
| group_id  | INTEGER | Granted group (NULL if user-based)          |
| role      | TEXT    | Permission role (viewer/editor/commenter)   |

### 3.3.6 GROUPS TABLE

| Field | Type    | Description                    |
|-------|---------|--------------------------------|
| id    | INTEGER | Primary key (auto-increment)   |
| name  | TEXT    | Unique group name              |

### 3.3.7 GROUP_MEMBERS TABLE

| Field    | Type    | Description                   |
|----------|---------|-------------------------------|
| group_id | INTEGER | Reference to group            |
| username | TEXT    | Member username               |

### 3.3.8 PUBLIC_LINKS TABLE

| Field       | Type      | Description                            |
|-------------|-----------|----------------------------------------|
| id          | INTEGER   | Primary key (auto-increment)           |
| token       | TEXT      | Unique public access token             |
| stored_name | TEXT      | Referenced file (NULL if folder link)  |
| folder_id   | INTEGER   | Referenced folder (NULL if file link)  |
| created_by  | TEXT      | Link creator username                  |
| created_at  | TIMESTAMP | Creation timestamp                     |
| expires_at  | TIMESTAMP | Expiration timestamp (optional)        |

### 3.3.9 FILE_REQUESTS TABLE

| Field          | Type      | Description                           |
|----------------|-----------|---------------------------------------|
| id             | INTEGER   | Primary key (auto-increment)          |
| requester      | TEXT      | Username requesting the file          |
| target_user    | TEXT      | Username expected to provide file     |
| description    | TEXT      | Request description/message           |
| file_limit_mb  | INTEGER   | Maximum file size allowed (MB)        |
| status         | TEXT      | Request status (PENDING/FULFILLED)    |
| created_at     | TIMESTAMP | Request creation timestamp            |
| fulfilled_file | TEXT      | Stored name of fulfilled file         |

**Explanation:**
The database design follows a normalized relational schema. Permissions use a dual-column approach (username OR group_id) to support both individual and group-based sharing in a single table. Folder permissions are inherited by contained files through recursive access checks. The public_links table supports both file and folder sharing via token-based URLs.

**Advantages of Using SQLite:**
- Zero configuration — no server setup required.
- Single-file database — easy backup and portability.
- ACID-compliant with WAL journaling for concurrent access.
- Built-in Python support via sqlite3 module.
- Lightweight footprint suitable for self-hosted deployments.
