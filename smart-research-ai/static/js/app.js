/* ═══════════════════════════════════════════════════════════
   SMART RESEARCH AI — Frontend JavaScript
   ═══════════════════════════════════════════════════════════ */

// ── Toast Notifications ──────────────────────────────────────
function showToast(message, type = 'success') {
    const container = document.getElementById('toastContainer');
    if (!container) return;
    
    const toast = document.createElement('div');
    toast.className = `toast ${type}`;
    const icon = type === 'success' ? 'check_circle' : 'error';
    toast.innerHTML = `<span class="material-symbols-outlined" style="font-size:18px;">${icon}</span> ${message}`;
    container.appendChild(toast);
    
    setTimeout(() => {
        toast.style.opacity = '0';
        toast.style.transform = 'translateY(-10px)';
        toast.style.transition = 'all 0.3s ease';
        setTimeout(() => toast.remove(), 300);
    }, 3000);
}

// ── Document Upload ──────────────────────────────────────────
function uploadDocument(input) {
    const file = input.files[0];
    if (!file) return;

    const formData = new FormData();
    formData.append('file', file);

    showToast('Uploading ' + file.name + '...', 'success');

    fetch('/api/upload', {
        method: 'POST',
        body: formData
    })
    .then(r => r.json())
    .then(data => {
        if (data.success) {
            showToast('Document uploaded successfully!', 'success');
            setTimeout(() => location.reload(), 1000);
        } else {
            showToast(data.error || 'Upload failed', 'error');
        }
    })
    .catch(err => {
        showToast('Upload failed: ' + err.message, 'error');
    });

    input.value = '';
}

// ── Active Nav Highlight ─────────────────────────────────────
document.addEventListener('DOMContentLoaded', function() {
    // Add fade-in animation to cards
    document.querySelectorAll('.card, .doc-card, .studio-card, .analytics-stat').forEach((el, i) => {
        el.style.animationDelay = (i * 0.05) + 's';
        el.classList.add('fade-in');
    });
});
