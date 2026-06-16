/**
 * Progress tracking — client-side utilities
 */

document.addEventListener('DOMContentLoaded', function() {

    // ── Animate Progress Bars on Load ───────────────────────
    const progressBars = document.querySelectorAll('.progress-bar-fill');
    progressBars.forEach(bar => {
        const targetWidth = bar.style.width;
        bar.style.width = '0%';
        requestAnimationFrame(() => {
            setTimeout(() => {
                bar.style.width = targetWidth;
            }, 200);
        });
    });

    // ── Animate Stat Values ────────────────────────────────
    const statValues = document.querySelectorAll('.stat-value');
    statValues.forEach(el => {
        const text = el.textContent.trim();
        const match = text.match(/^(\d+)/);
        if (match) {
            const target = parseInt(match[1]);
            const suffix = text.replace(match[1], '');
            let current = 0;
            const step = Math.max(1, Math.ceil(target / 30));
            const interval = setInterval(() => {
                current += step;
                if (current >= target) {
                    current = target;
                    clearInterval(interval);
                }
                el.textContent = current + suffix;
            }, 30);
        }
    });

    // ── Course Card Hover Effects ───────────────────────────
    const courseCards = document.querySelectorAll('.course-card');
    courseCards.forEach(card => {
        card.addEventListener('mouseenter', function() {
            this.style.transform = 'translateY(-4px)';
        });
        card.addEventListener('mouseleave', function() {
            this.style.transform = 'translateY(0)';
        });
    });
});

/**
 * Fetch progress from API and update UI
 */
async function refreshProgress(courseId) {
    try {
        const response = await fetch(`/api/progress/${courseId}`);
        const data = await response.json();
        return data;
    } catch (error) {
        console.error('Error fetching progress:', error);
        return null;
    }
}
