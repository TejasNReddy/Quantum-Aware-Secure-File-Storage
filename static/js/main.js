/**
 * main.js - Common scripts for the application
 */

/* =========================================
   Menu & UI Toggles
   ========================================= */

function toggleMenu(event, menuId) {
    event.stopPropagation();
    document.querySelectorAll('.options-menu').forEach(m => {
        if (m.id !== menuId) m.classList.remove('show');
    });
    const menu = document.getElementById(menuId);
    if (menu) menu.classList.toggle('show');
}

document.addEventListener('click', function () {
    document.querySelectorAll('.options-menu').forEach(m => m.classList.remove('show'));
});

function toggleFolderForm() {
    const f = document.getElementById("folderForm");
    if (f) f.style.display = (f.style.display === "none") ? "block" : "none";
}

function updateFileName(requestId) {
    const input = document.getElementById(`file-input-${requestId}`);
    const nameSpan = document.getElementById(`file-name-${requestId}`);
    if (input && input.files && input.files[0]) {
        nameSpan.textContent = input.files[0].name;
        nameSpan.style.color = '#333';
    } else if (nameSpan) {
        nameSpan.textContent = 'No file chosen';
        nameSpan.style.color = '#666';
    }
}

/* =========================================
   Toast Notifications
   ========================================= */

function showToast(message) {
    const container = document.getElementById('toastContainer');
    if (!container) return;
    const toast = document.createElement('div');
    toast.className = 'toast';
    toast.textContent = message;
    container.appendChild(toast);
    setTimeout(() => {
        toast.style.opacity = '0';
        toast.style.transform = 'translateX(100%)';
        toast.style.transition = 'all 0.3s ease';
        setTimeout(() => toast.remove(), 300);
    }, 3000);
}

// Check for flash messages on load
document.addEventListener('DOMContentLoaded', () => {
    const flashDiv = document.getElementById('flash-messages');
    if (flashDiv) {
        try {
            const messages = JSON.parse(flashDiv.dataset.messages || '[]');
            if (Array.isArray(messages)) {
                messages.forEach(msg => {
                    // msg is [category, message] or just string depending on Flask config, 
                    // but with get_flashed_messages(with_categories=true) it is [category, message]
                    const text = Array.isArray(msg) ? msg[1] : msg;
                    showToast(text);
                });
            }
        } catch (e) {
            console.error('Error parsing flash messages:', e);
        }
    }
});

/* =========================================
   Confirmation Modal
   ========================================= */

function showConfirm(message, onConfirm) {
    const modal = document.getElementById('confirmModal');
    if (!modal) return;
    document.getElementById('confirmMessage').textContent = message;
    modal.style.display = 'flex';

    const okBtn = document.getElementById('confirmOkBtn');
    const cancelBtn = document.getElementById('confirmCancelBtn');

    const cleanup = () => {
        modal.style.display = 'none';
        okBtn.onclick = null;
        cancelBtn.onclick = null;
    };

    okBtn.onclick = () => {
        cleanup();
        onConfirm();
    };

    cancelBtn.onclick = () => {
        cleanup();
    };
}

/* =========================================
   Unified Share Modal
   ========================================= */

/* =========================================
   Unified Share Modal
   ========================================= */

let currentShareItem = { id: null, type: null, name: null };

function openShareModal(id, type, name) {
    currentShareItem = { id, type, name };
    const modal = document.getElementById('unifiedShareModal');
    if (!modal) return;

    document.getElementById('shareModalTitle').textContent = `Share ${name}`;
    modal.style.display = 'flex';
    switchShareTab('people');
    loadGroups();
}

function closeShareModal() {
    const modal = document.getElementById('unifiedShareModal');
    if (modal) modal.style.display = 'none';
}

function switchShareTab(tabId) {
    // Buttons
    document.querySelectorAll('.share-tab').forEach(btn => btn.classList.remove('active'));
    const activeBtn = document.getElementById(`tabBtn-${tabId}`);
    if (activeBtn) activeBtn.classList.add('active');

    // Content
    document.querySelectorAll('.share-tab-content').forEach(content => content.style.display = 'none');
    const activeContent = document.getElementById(`tab-${tabId}`);
    if (activeContent) activeContent.style.display = 'block';

    if (tabId === 'manage') loadPermissions();
    if (tabId === 'public') loadPublicLinks();
}

function loadGroups() {
    fetch('/api/groups')
        .then(res => res.json())
        .then(data => {
            const select = document.getElementById('shareGroupId');
            if (!select) return;
            select.innerHTML = '<option value="">Select a group...</option>';
            if (data.groups) {
                data.groups.forEach(g => {
                    const opt = document.createElement('option');
                    opt.value = g.id;
                    opt.textContent = g.name;
                    select.appendChild(opt);
                });
            }
        }).catch(err => console.error("Error loading groups:", err));
}

function handleShareSubmit(e, targetType) {
    e.preventDefault();
    const usernameInput = document.getElementById('shareUsername');
    const groupIdSelect = document.getElementById('shareGroupId');

    let payload = {
        role: 'viewer' // Default
    };

    if (targetType === 'user') {
        payload.username = usernameInput.value.trim();
        if (!payload.username) return;
    } else {
        payload.group_id = groupIdSelect.value;
        if (!payload.group_id) return;
    }

    if (currentShareItem.type === 'file') {
        payload.stored_name = currentShareItem.id;
    } else {
        payload.folder_id = currentShareItem.id;
    }

    const endpoint = targetType === 'user' ? '/api/share/user' : '/api/share/group';

    fetch(endpoint, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload)
    })
        .then(res => res.json())
        .then(data => {
            if (data.status === "success") {
                showToast("Shared successfully!");
                if (targetType === 'user') usernameInput.value = '';
                // If on manage tab, reload
                if (document.getElementById('tab-manage').style.display === 'block') loadPermissions();
            } else {
                alert(data.error || "Failed to share.");
            }
        })
        .catch(err => alert("Error communicating with server."));
}

function loadPermissions() {
    const tbody = document.getElementById('shareManageTable');
    if (!tbody) return;
    tbody.innerHTML = '<tr><td colspan="2" style="text-align:center; padding:20px;">Loading...</td></tr>';

    const endpoint = currentShareItem.type === 'file'
        ? `/api/permissions/${currentShareItem.id}`
        : `/api/permissions/folder/${currentShareItem.id}`;

    fetch(endpoint)
        .then(res => res.json())
        .then(data => {
            tbody.innerHTML = '';
            const perms = data.permissions || [];
            if (perms.length === 0) {
                tbody.innerHTML = '<tr><td colspan="2" style="text-align:center; padding:20px; color:#999;">Not shared with anyone yet.</td></tr>';
                return;
            }
            perms.forEach(p => {
                const tr = document.createElement('tr');
                tr.className = 'share-manage-row';
                tr.innerHTML = `
                    <td style="padding: 12px 10px;">
                        <div style="font-weight: 500;">${p.name}</div>
                        <div style="font-size: 0.75rem; color: #888;">${p.role || 'viewer'}</div>
                    </td>
                    <td style="text-align: right; padding: 12px 10px;">
                        <button onclick="revokeUnified('${p.type}', '${p.name}', '${p.id || ''}')" 
                            style="color: #c62828; cursor: pointer; background:none; border:none; font-size: 0.85rem; font-weight: 500;">Revoke</button>
                    </td>
                `;
                tbody.appendChild(tr);
            });
        })
        .catch(err => {
            tbody.innerHTML = '<tr><td colspan="2" style="text-align:center; color:red; padding:10px;">Error loading permissions</td></tr>';
        });
}

function loadPublicLinks() {
    const container = document.getElementById('publicLinkContainer');
    if (!container) return;
    container.innerHTML = '<span style="color:#999;">Loading...</span>';

    // We don't have a direct "list all public links for this item" API that is easy to call here 
    // unless we use /share-links data or create one. 
    // In this project, it seems public links are managed by searching.
    // For simplicity, let's assume we can only have ONE public link per item for now as per schema.

    // Actually, let's just show an "Active" state if it exists.
    // We'll peek at the share-links data or just allow generating a new one.
    container.innerHTML = '<span style="color:#999;">Click below to generate a new link.</span>';
}

function generatePublicLink() {
    let payload = {};
    if (currentShareItem.type === 'file') {
        payload.stored_name = currentShareItem.id;
    } else {
        payload.folder_id = currentShareItem.id;
    }

    fetch('/api/create_link', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(payload)
    })
        .then(res => res.json())
        .then(data => {
            if (data.status === 'success') {
                const url = data.url || `${window.location.origin}/s/${data.token}`;
                const container = document.getElementById('publicLinkContainer');
                container.innerHTML = `
                <div style="width: 100%;">
                    <div style="font-size: 0.8rem; color: #2e7d32; font-weight: 600; margin-bottom: 5px;">✓ Link Created</div>
                    <div style="display: flex; gap: 5px;">
                        <input type="text" value="${url}" readonly style="flex: 1; padding: 5px; font-size: 0.8rem; border: 1px solid #ddd; border-radius: 4px; margin: 0;">
                        <button onclick="copyLinkToClipboard('${url}')" class="upload-btn" style="padding: 5px 10px; margin: 0; font-size: 0.75rem;">Copy</button>
                    </div>
                </div>
            `;
                showToast('Public link generated!');
            } else {
                alert(data.error || "Failed to create public link.");
            }
        })
        .catch(err => alert("Error communicating with server."));
}

function copyLinkToClipboard(url) {
    navigator.clipboard.writeText(url).then(() => {
        showToast("Link copied to clipboard!");
    });
}

function revokeUnified(type, name, groupId) {
    showConfirm(`Revoke access for ${name}?`, () => {
        let payload = {
            type: type,
            name: type === 'user' ? name : null,
            id: type === 'group' ? groupId : null
        };

        if (currentShareItem.type === 'file') {
            payload.stored_name = currentShareItem.id;
        } else {
            payload.folder_id = currentShareItem.id;
        }

        fetch("/revoke_access", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify(payload)
        })
            .then(res => res.json())
            .then(data => {
                if (data.status === "success") {
                    showToast("Access revoked.");
                    loadPermissions();
                } else {
                    alert(data.error || "Failed to revoke access.");
                }
            })
            .catch(err => alert("Error communicating with server."));
    });
}

