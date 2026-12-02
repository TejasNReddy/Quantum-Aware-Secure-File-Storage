/**
 * share_links.js - Logic for share management page
 */

let currentManageId = null;
let currentManageType = null;

// Global function to call from onclick
function shareWithUser() {
    const usernameInput = document.getElementById("shareUsernameInput");
    const roleSelect = document.getElementById("shareRoleSelect");
    const username = usernameInput.value.trim();
    const role = roleSelect.value;

    if (!username) {
        alert("Please enter a username.");
        return;
    }

    let payload = { username: username, role: role };
    if (currentManageType === 'file') {
        payload.stored_name = currentManageId;
    } else {
        payload.folder_id = currentManageId;
    }

    fetch("/api/share/user", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload)
    })
        .then(res => res.json())
        .then(data => {
            if (data.status === "success") {
                usernameInput.value = "";
                // Refresh permissions
                openManageModal(currentManageId, currentManageType);
                if (typeof showToast === 'function') showToast("User added successfully!");
                else alert("User added successfully!");
            } else {
                alert(data.error || "Failed to share.");
            }
        })
        .catch(err => alert("Error communicating with server."));
}

function createLink(id, type) {
    let payload = {};
    if (type === 'file') {
        payload.stored_name = id;
    } else {
        payload.folder_id = id;
    }

    fetch('/api/create_link', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(payload)
    })
        .then(res => res.json())
        .then(data => {
            if (data.status === 'success') {
                location.reload();
            } else {
                alert(data.error || "Failed to create public link.");
            }
        })
        .catch(err => alert("Error communicating with server."));
}

function revokeLink(token, id) {
    showConfirm('Revoke this public link?', () => {
        fetch('/api/revoke_link', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ token: token })
        })
            .then(res => res.json())
            .then(data => {
                if (data.status === 'success') {
                    location.reload();
                } else {
                    alert(data.error || "Failed to revoke link.");
                }
            })
            .catch(err => alert("Error communicating with server."));
    });
}


function copyToClipboard(token) {
    const url = `${window.location.origin}/s/${token}`;
    navigator.clipboard.writeText(url).then(() => {
        if (typeof showToast === 'function') showToast('Link copied to clipboard!');
        else alert('Link copied to clipboard!');
    });
}

function openManageModal(id, type) {
    currentManageId = id;
    currentManageType = type;

    document.getElementById("manageModal").style.display = "flex";

    // Bind share button
    document.getElementById("shareParamsBtn").onclick = shareWithUser;

    // Clear input
    document.getElementById("shareUsernameInput").value = "";

    let url = "";
    if (type === 'file') {
        url = `/api/permissions/${id}`;
    } else {
        url = `/api/permissions/folder/${id}`;
    }

    fetch(url)
        .then(res => res.json())
        .then(data => {
            const tbody = document.getElementById("permTableBody");
            tbody.innerHTML = "";
            if (data.permissions && data.permissions.length > 0) {
                data.permissions.forEach(p => {
                    const tr = document.createElement("tr");
                    const roleDisplay = p.role ? `(${p.role})` : '(viewer)';
                    tr.innerHTML = `
                        <td style="padding: 10px 0;">${p.type === 'group' ? '👥' : '👤'} ${p.name} <span style="color:#888; font-size:0.9em;">${roleDisplay}</span></td>
                        <td style="text-align: right;">
                            <button onclick="revokePerm('${p.type}', '${p.name}', '${p.id || ''}')" 
                                style="color: red; cursor: pointer; background:none; border:none; text-decoration:underline;">Revoke</button>
                        </td>
                    `;
                    tbody.appendChild(tr);
                });
            } else {
                tbody.innerHTML = "<tr><td colspan='2' style='text-align:center; color:#888; padding:20px;'>No direct shares</td></tr>";
            }
        });
}

function closeManageModal() {
    document.getElementById("manageModal").style.display = "none";
    currentManageId = null;
    currentManageType = null;
}

function revokePerm(type, name, id) {
    let payload = { type: type, name: name, id: id };
    if (currentManageType === 'file') {
        payload.stored_name = currentManageId;
    } else {
        payload.folder_id = currentManageId;
    }

    fetch("/revoke_access", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload)
    }).then(() => openManageModal(currentManageId, currentManageType));
}

window.onclick = function (event) {
    if (event.target == document.getElementById("manageModal")) {
        closeManageModal();
    }
}
