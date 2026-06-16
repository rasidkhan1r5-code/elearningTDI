/**
 * Admin back-office interactions
 */

document.addEventListener('DOMContentLoaded', function() {

    // ── Sidebar Active State ───────────────────────────────
    const currentPath = window.location.pathname;
    document.querySelectorAll('.sidebar-link').forEach(link => {
        if (link.getAttribute('href') === currentPath) {
            link.classList.add('active');
        }
    });

    // ── Confirm Delete Actions ─────────────────────────────
    document.querySelectorAll('form[onsubmit*="confirm"]').forEach(form => {
        // Already handled inline
    });

    // ── Animate Stats on Admin Dashboard ───────────────────
    const statValues = document.querySelectorAll('.stat-value');
    statValues.forEach(el => {
        const text = el.textContent.trim();
        const match = text.match(/^(\d+)/);
        if (match) {
            const target = parseInt(match[1]);
            const suffix = text.replace(match[1], '');
            let current = 0;
            const step = Math.max(1, Math.ceil(target / 25));
            const interval = setInterval(() => {
                current += step;
                if (current >= target) {
                    current = target;
                    clearInterval(interval);
                }
                el.textContent = current + suffix;
            }, 40);
        }
    });

    // ── Modal Close on Background Click ────────────────────
    document.querySelectorAll('.modal-overlay').forEach(overlay => {
        overlay.addEventListener('click', function(e) {
            if (e.target === this) {
                this.classList.remove('active');
            }
        });
    });

    // ── Keyboard Shortcut: Escape to Close Modal ───────────
    document.addEventListener('keydown', function(e) {
        if (e.key === 'Escape') {
            document.querySelectorAll('.modal-overlay.active').forEach(modal => {
                modal.classList.remove('active');
            });
        }
    });

    // ── Mobile Sidebar Toggle ──────────────────────────────
    // Close sidebar when clicking outside on mobile
    document.addEventListener('click', function(e) {
        const sidebar = document.getElementById('adminSidebar');
        const toggle = document.querySelector('.admin-mobile-toggle');
        if (sidebar && sidebar.classList.contains('open')) {
            if (!sidebar.contains(e.target) && e.target !== toggle) {
                sidebar.classList.remove('open');
            }
        }
    });

    // ── Table Row Hover ────────────────────────────────────
    document.querySelectorAll('.data-table tbody tr').forEach(row => {
        row.style.cursor = 'default';
    });
});
