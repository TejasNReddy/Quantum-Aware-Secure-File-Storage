# 1. INTRODUCTION

In the era of rapid digital transformation, cyberattacks, data breaches, and the looming threat of quantum computing have placed data security at the forefront of technological priorities. Organizations and individuals rely on encryption to protect sensitive files during storage and transmission, yet the advancement of quantum computers threatens to render classical cryptographic algorithms — such as RSA and ECC — obsolete. The project **Quantum File Cryptography (Quantum-Safe Encrypted File Storage and Sharing System)** is designed to address this challenge by implementing post-quantum cryptographic algorithms to secure file storage, sharing, and management in a web-based environment.

Quantum File Cryptography leverages cutting-edge post-quantum algorithms such as **CRYSTALS-Kyber** for key encapsulation and **CRYSTALS-Dilithium** for digital signatures, combined with **ChaCha20-Poly1305** for high-performance symmetric encryption. It utilizes **Flask**, a lightweight Python web framework, as its core application layer. The system provides a comprehensive file management platform — including user authentication, encrypted file upload and download, folder management, role-based access control (RBAC), group-based sharing, public link generation, and file request workflows — all secured with quantum-resistant cryptography.

The project also integrates **SHA-3 (SHA3-256)** hashing for integrity verification, **SQLite** for lightweight metadata persistence, and **Werkzeug** for secure password hashing. By combining these components through a modular architecture, the system delivers both military-grade encryption and user-friendly file management capabilities, ensuring that files remain confidential and tamper-proof even against future quantum-capable adversaries.

Through this project, the goal is to demonstrate how post-quantum cryptographic primitives can be practically integrated into everyday file management systems to future-proof data security. Quantum File Cryptography is not just a storage tool — it represents the evolution of file security systems into quantum-resilient, access-controlled platforms designed to protect digital assets against both current and emerging threats.

---

## 1.1 PROJECT DESCRIPTION

In the modern era of digital transformation, data security and privacy have become critical concerns for individuals and organizations alike. With the rapid advancement of quantum computing, traditional encryption algorithms such as RSA and Elliptic Curve Cryptography (ECC) face the existential threat of being broken by sufficiently powerful quantum computers running Shor's algorithm. The project **Quantum File Cryptography (Quantum-Safe Encrypted File Storage and Sharing System)** is a next-generation secure file management platform designed to bridge the gap between traditional file storage solutions and quantum-resistant security standards.

The Quantum File Cryptography system is a web-based, modular, and extensible file management application that leverages the **Flask micro-framework** to orchestrate multiple cryptographic modules and storage services. It integrates state-of-the-art post-quantum cryptographic algorithms including **CRYSTALS-Kyber** (for Key Encapsulation Mechanism), **CRYSTALS-Dilithium** (for Digital Signatures), **ChaCha20-Poly1305** (for Authenticated Encryption), and **SHA3-256** (for Integrity Hashing). Each cryptographic layer contributes a specialized capability — key exchange, authentication, encryption, or integrity verification — to create a holistic quantum-safe security ecosystem.

The architecture follows a **layered modular design**, in which independent modules handle cryptographic operations, file management, user authentication, access control, and sharing workflows. The application acts as the central controller, processing user inputs (file uploads, share requests, access permissions) and delegating tasks to relevant cryptographic and storage modules.

The project's novelty lies in its **fusion of post-quantum cryptography with practical file management**, allowing users to securely store, share, and manage files through an intuitive web interface. Instead of manually encrypting files or managing cryptographic keys, users can simply upload files through a drag-and-drop interface, and the system automatically encrypts them using Kyber-encapsulated symmetric keys, signs them with Dilithium signatures, and stores them securely on the server.

This system not only protects files against current threats but also ensures quantum resilience, access transparency, and data integrity by implementing role-based permissions, group sharing, and public link generation with full audit trails.

---

## 1.2 PROBLEM STATEMENT

The proliferation of cloud storage services and digital file sharing has led to increased vulnerability of sensitive data. The core security threats facing current file storage systems include:

- **Quantum Computing Threat:** Algorithms like RSA and ECC, which underpin most modern encryption, are vulnerable to Shor's algorithm on quantum computers.
- **Data Breaches:** Centralized cloud storage services are frequent targets for cyberattacks, exposing unencrypted or weakly encrypted files.
- **Lack of Granular Access Control:** Most file storage systems offer limited sharing controls, making it difficult to enforce role-based permissions.
- **Integrity Verification:** Files may be tampered with during transit or storage without detection if digital signatures are not employed.
- **Privacy Concerns:** Third-party cloud providers may access or analyze stored files, compromising user privacy.

Conventional encrypted file storage systems rely on classical cryptographic algorithms that will become insecure once large-scale quantum computers are realized. Similarly, existing solutions like Google Drive, Dropbox, or OneDrive offer convenience but lack end-to-end post-quantum encryption, fine-grained access control, and self-hosted privacy guarantees.

Hence, the problem is **the absence of a unified, quantum-safe, self-hosted file management system that encrypts files using post-quantum algorithms, provides role-based access control, and ensures data integrity through digital signatures.**

Quantum File Cryptography addresses this gap by offering a secure, self-hosted, and extensible solution. It utilizes post-quantum cryptography to protect files at rest and role-based access control to manage sharing permissions dynamically.

---

## 1.3 EXISTING SYSTEM

The current landscape of encrypted file storage systems can be categorized into three main classes:

1. **Cloud Storage Services:** Systems like Google Drive, Dropbox, and OneDrive provide convenient file storage and sharing but rely on server-side encryption using classical algorithms. Users have limited control over encryption keys, and data is potentially accessible to the service provider.

2. **End-to-End Encrypted Storage:** Services such as Tresorit and SpiderOak offer end-to-end encryption but use classical cryptographic primitives (AES, RSA) that are vulnerable to future quantum attacks. They also operate as proprietary, closed-source solutions.

3. **Manual Encryption Tools:** Tools like VeraCrypt, GPG, and 7-Zip allow users to encrypt files manually before uploading. However, they require technical expertise, lack integrated file management, and do not provide sharing or access control features.

Thus, existing systems either **sacrifice user control for convenience** or require **significant technical knowledge** without providing quantum-safe guarantees.

Moreover, they often lack integrated features such as role-based access control, group sharing, folder management, public link generation, and file request workflows — features essential for collaborative environments.

---

## 1.4 LIMITATIONS OF EXISTING SYSTEM

The limitations of existing systems can be summarized as follows:

- **Quantum Vulnerability:** All mainstream encryption relies on RSA, AES, or ECC, which will be compromised by quantum computers.
- **Lack of Self-Hosting:** Most solutions depend on third-party cloud infrastructure, reducing user control over data.
- **Limited Access Control:** Basic sharing options without role-based permissions (viewer, editor, commenter).
- **No Digital Signatures:** File integrity cannot be verified cryptographically.
- **Fragmented Workflow:** Separate tools required for encryption, storage, and sharing.
- **Cost:** Enterprise-grade encrypted storage solutions require expensive subscriptions.
- **No Integrated File Requests:** Users cannot request files from others with defined constraints within the same platform.

These limitations motivated the development of Quantum File Cryptography, a self-hosted system combining post-quantum encryption with comprehensive file management.

---

## 1.5 PROPOSED SYSTEM

The Proposed System – **Quantum File Cryptography** integrates post-quantum cryptography with intuitive file management. It leverages Flask, a lightweight Python web framework, to design and orchestrate interconnected modules for encryption, storage, access control, and sharing. The cryptographic layer is built upon NIST-standardized post-quantum algorithms.

Key design highlights:

- **Flask Web Framework:** Acts as the backbone for routing, session management, and template rendering.
- **CRYSTALS-Kyber (KEM):** Provides quantum-safe key encapsulation for symmetric key exchange during file encryption.
- **CRYSTALS-Dilithium:** Generates quantum-resistant digital signatures for file integrity verification.
- **ChaCha20-Poly1305:** Performs authenticated symmetric encryption of file contents with high performance.
- **SHA3-256:** Provides quantum-safe hashing for key derivation and integrity checks.
- **SQLite Database:** Manages metadata for users, files, folders, permissions, groups, and public links.
- **Werkzeug Security:** Handles secure password hashing and verification for user authentication.
- **Role-Based Access Control:** Supports owner, editor, commenter, and viewer roles for files and folders.

This combination results in a **self-contained quantum-safe file management ecosystem** that is customizable, scalable, and access-controlled.

---

## 1.6 OBJECTIVES

The main objectives of the system are:

1. To create a quantum-safe file storage system using post-quantum cryptographic algorithms (Kyber and Dilithium).
2. To implement authenticated encryption (ChaCha20-Poly1305) for securing file contents at rest.
3. To provide a role-based access control system with granular permissions (owner, editor, commenter, viewer).
4. To enable secure file sharing through user-level, group-level, and public link mechanisms.
5. To ensure data integrity through digital signatures on all encrypted files.
6. To design a modular and maintainable architecture separating cryptographic, storage, and presentation layers.
7. To provide folder management with hierarchical structure, drag-and-drop upload, and ZIP download capabilities.
8. To implement a file request workflow for collaborative file exchange.

---

## 1.7 BENEFITS OF THE PROPOSED SYSTEM

The proposed Quantum File Cryptography system provides multiple benefits over conventional storage solutions:

- **Quantum Resilience:** Files remain secure against both classical and quantum computing attacks.
- **Self-Hosted Privacy:** Data remains entirely within the user's infrastructure.
- **Role-Based Access:** Fine-grained permissions (owner, editor, commenter, viewer) for files and folders.
- **Digital Signatures:** Every encrypted file is signed for tamper detection.
- **Integrated Workflow:** Upload, encrypt, share, and manage files in a single platform.
- **Group Sharing:** Create groups and share resources with multiple users simultaneously.
- **Public Links:** Generate shareable links for external access without requiring registration.
- **File Requests:** Request files from other users with size constraints and tracking.
- **Cost-Effective:** Built using open-source frameworks (Flask, SQLite, Python cryptography libraries).
- **Extensible Architecture:** Designed for easy addition of new cryptographic algorithms or storage backends.
