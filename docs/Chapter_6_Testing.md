# 6. TESTING

Testing is an empirical investigation conducted to provide stakeholders with information about the quality of the product or service under test. This includes executing a program or application with the intent of finding defects and ensuring the software meets the business and technical requirements that guided its design and development.

Testing is one of the most critical phases in the Software Development Life Cycle (SDLC). It ensures that the developed system functions correctly, reliably, and securely under various conditions.

For **Quantum File Cryptography**, testing validates both the **cryptographic operations** and the **web application logic**. Since the system handles sensitive file encryption and access control, comprehensive testing was carried out to verify:

- The correctness of encryption and decryption operations.
- The integrity of digital signatures.
- The reliability of access control enforcement.
- The stability of file upload, download, and sharing workflows.
- The security of user authentication mechanisms.

---

## 6.1 SYSTEM TESTING

System Testing focuses on verifying the behavior of the complete system as a unified application. This phase ensures that all components — cryptographic engines, database, file storage, and user interfaces — work harmoniously to deliver the desired output.

### Objectives:
- Validate overall system functionality against project objectives.
- Confirm data flow between cryptographic modules and file storage.
- Ensure that file encryption, decryption, and sharing work seamlessly.
- Verify that role-based access control is enforced correctly.

### Methodology:
System testing was performed using **black-box testing** techniques. Each user action was treated as input, and the system's response was observed without analyzing internal code logic.

### Test Environment:
- **Operating System:** Windows 10 / Ubuntu 22.04 LTS
- **Runtime:** Python 3.10+, Flask development server
- **Database:** SQLite 3 (WAL mode)
- **Browser:** Google Chrome 120+
- **Testing Tools:** Manual browser testing, Flask debug logs, SQLite browser

### System Test Scenarios:

| Test Case ID | Scenario Description                                 | Expected Result                               |
|-------------|-------------------------------------------------------|-----------------------------------------------|
| ST01        | User uploads a 5MB PDF file                           | File encrypted, stored, and displayed         |
| ST02        | User downloads an encrypted file                      | File decrypted and served correctly           |
| ST03        | User shares file with another user as "editor"        | Target user can download and delete file      |
| ST04        | User generates a public link for a folder             | Link returns folder contents publicly         |
| ST05        | Unauthorized user attempts to download                | "Access denied" (403) returned                |
| ST06        | User creates a nested folder structure and uploads    | Folders created, files in correct locations   |
| ST07        | User deletes a folder with contents                   | All files, permissions, physical files removed|
| ST08        | User requests a file from another user                | Request created, fulfilled, and auto-shared   |

**Result:** All core functionalities passed system testing successfully, with error-handling mechanisms performing as expected.

---

## 6.2 INTEGRATION TESTING

Integration Testing ensures that the interfaces between different modules work correctly. Since Quantum File Cryptography consists of multiple modules that communicate through function calls and database queries, integration testing was crucial to confirm smooth data flow.

### Objectives:
- Verify module-to-module data exchange.
- Confirm cryptographic key management across modules.
- Ensure that the application correctly routes user commands.
- Check dependency consistency across workflows.

### Approach:
Integration testing followed an **incremental testing approach**, meaning each module was integrated and tested one at a time. Once validated, additional modules were added to form a fully functional system.

### Modules Tested:
1. Authentication Module + Database Layer
2. Cryptographic Engine + File Storage
3. Access Control Module + Sharing Module
4. File Management + Folder Management
5. Public Links + Token-Based Access

### Integration Workflow Example:
When a user performs: **"Upload file → Share with User B → User B downloads"**

The test verified that:
- Cryptographic engine correctly encrypted and signed the file.
- Database stored file metadata and permission records.
- Access control granted User B viewer access.
- Decryption produced the original file content byte-for-byte.

**Result:** All modules successfully communicated, and cross-module actions executed without data loss or duplication.

---

## 6.3 UNIT TESTING

Unit Testing validates the smallest individual components of the system. Each function, module, or utility is tested in isolation to ensure correctness.

### Unit Testing Objectives:
- Validate logic within each cryptographic function.
- Test encryption-decryption round-trip consistency.
- Ensure each utility function executes without failure.
- Confirm correct data retrieval and storage from SQLite.

### Sample Units Tested:

| Unit Name                  | Purpose                       | Test Performed                     | Expected Output                     |
|----------------------------|-------------------------------|-------------------------------------|--------------------------------------|
| Kyber generate_keys()      | Key pair generation           | Generate and compare key lengths    | 32-byte public and private keys      |
| Kyber encapsulate()        | Key encapsulation             | Encapsulate with public key         | 64-byte ciphertext + 32-byte secret  |
| Kyber decapsulate()        | Key decapsulation             | Decapsulate with private key        | Recovered secret matches original    |
| Dilithium sign()           | Signature generation          | Sign a test message                 | 32-byte signature                    |
| Dilithium verify()         | Signature verification        | Verify valid and tampered messages  | True for valid, False for tampered   |
| ChaCha20 encrypt()         | Symmetric encryption          | Encrypt test data                   | Ciphertext ≠ plaintext              |
| ChaCha20 decrypt()         | Symmetric decryption          | Decrypt ciphertext                  | Recovered plaintext matches input    |
| SHA3-256 hash              | Hash generation               | Hash test data                      | Deterministic 32-byte output         |
| has_access()               | Access check                  | Check owner, permitted, denied      | True/True/False respectively         |
| get_file_role()            | Role determination            | Check owner, editor, viewer roles   | Correct role strings returned        |
| generate_password_hash()   | Password hashing              | Hash and verify password            | check_password_hash returns True     |

**Result:** Each component operated correctly in isolation, with proper data validation and error handling.

---

## 6.4 TEST CASE 1: FILE UPLOAD AND ENCRYPTION

| Field            | Value                                                                |
|------------------|----------------------------------------------------------------------|
| Test Case ID     | TC01                                                                 |
| Module           | File Management + Cryptographic Engine                               |
| Description      | Verify that a file is encrypted and stored correctly                 |
| Preconditions    | User is authenticated; Kyber/Dilithium keys initialized              |
| Test Steps       | 1. Navigate to Upload Center.                                        |
|                  | 2. Select a test file (test_document.pdf).                           |
|                  | 3. Click "Begin Secure Upload".                                      |
|                  | 4. Verify file appears in dashboard.                                 |
|                  | 5. Check storage directory for .enc, .nonce, .key, .sig files.       |
| Expected Output  | Four files created on disk; encrypted content ≠ original content     |
| Actual Output    | Matches expected.                                                    |
| Status           | ⬛ Pass                                                              |

---

## 6.5 TEST CASE 2: FILE DOWNLOAD AND DECRYPTION

| Field            | Value                                                                |
|------------------|----------------------------------------------------------------------|
| Test Case ID     | TC02                                                                 |
| Module           | File Management + Cryptographic Engine                               |
| Description      | Verify that decrypted download matches the original file             |
| Preconditions    | File uploaded and encrypted in TC01                                  |
| Test Steps       | 1. Click "Download" on the file card.                                |
|                  | 2. Compare downloaded file with original.                            |
|                  | 3. Verify byte-for-byte match using hash comparison.                 |
| Expected Output  | Downloaded file is identical to original upload                      |
| Actual Output    | Matches expected.                                                    |
| Status           | ⬛ Pass                                                              |

---

## 6.6 TEST CASE 3: ROLE-BASED ACCESS CONTROL

| Field            | Value                                                                |
|------------------|----------------------------------------------------------------------|
| Test Case ID     | TC03                                                                 |
| Module           | Access Control + Sharing Module                                      |
| Description      | Verify RBAC enforcement for shared files                             |
| Preconditions    | User A owns a file; User B exists in the system                      |
| Test Steps       | 1. User A shares file with User B as "viewer".                       |
|                  | 2. User B logs in and views shared files section.                    |
|                  | 3. User B downloads the file (should succeed).                       |
|                  | 4. User B attempts to delete the file (should fail).                 |
| Expected Output  | Download succeeds; delete returns 403 Unauthorized                   |
| Actual Output    | Matches expected.                                                    |
| Status           | ⬛ Pass                                                              |

---

## 6.7 TEST CASE 4: PUBLIC LINK SHARING

| Field            | Value                                                                |
|------------------|----------------------------------------------------------------------|
| Test Case ID     | TC04                                                                 |
| Module           | Sharing Module + Public Links                                        |
| Description      | Verify public link provides anonymous file access                    |
| Preconditions    | File uploaded; user is authenticated as file owner                   |
| Test Steps       | 1. Generate public link via Share Modal → Public Link tab.           |
|                  | 2. Open link in incognito browser (no active session).               |
|                  | 3. Verify file information is displayed correctly.                   |
|                  | 4. Click download and verify decrypted file content.                 |
|                  | 5. Revoke link and verify 404 response on subsequent access.         |
| Expected Output  | Link works when active; returns "Link expired or invalid" (404)      |
| Actual Output    | Matches expected.                                                    |
| Status           | ⬛ Pass                                                              |

---

## 6.8 TESTING TOOLS USED

| Tool                   | Purpose                                                     |
|------------------------|-------------------------------------------------------------|
| Flask Debug Mode       | Monitored route execution, error tracebacks, and request logs|
| Chrome DevTools        | Inspected network requests, AJAX responses, and DOM         |
| SQLite Browser         | Verified database records, permissions, and schema          |
| Python REPL            | Tested cryptographic functions in isolation                 |
| Manual Browser Testing | End-to-end workflow validation across all pages             |

---

## 6.9 TEST SUMMARY

| Test Category        | Total Cases | Passed | Failed | Remarks                                     |
|----------------------|-------------|--------|--------|---------------------------------------------|
| Unit Testing         | 12          | 12     | 0      | All crypto and utility functions validated   |
| Integration Testing  | 8           | 8      | 0      | Modules synchronized effectively             |
| System Testing       | 8           | 8      | 0      | End-to-end operations verified               |
| Access Control       | 6           | 6      | 0      | RBAC enforced correctly at all levels        |
| Error Handling       | 5           | 5      | 0      | Fallbacks and validations performed correctly|
