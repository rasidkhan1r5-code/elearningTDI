/**
 * Quiz interaction logic — client-side
 * Handles answer selection visual feedback and form validation
 */

document.addEventListener('DOMContentLoaded', function() {

    // ── Answer Selection Feedback ──────────────────────────
    const answerOptions = document.querySelectorAll('.answer-option');

    answerOptions.forEach(option => {
        option.addEventListener('click', function() {
            const radio = this.querySelector('input[type="radio"]');
            if (radio) {
                radio.checked = true;

                // Remove selected class from siblings
                const parent = this.closest('.answer-options');
                parent.querySelectorAll('.answer-option').forEach(opt => {
                    opt.classList.remove('selected');
                });

                // Add selected class
                this.classList.add('selected');

                // Subtle animation
                this.style.transform = 'scale(1.02)';
                setTimeout(() => {
                    this.style.transform = 'scale(1)';
                }, 150);
            }
        });
    });

    // ── Form Submission Validation ──────────────────────────
    const quizForm = document.getElementById('quizForm');
    if (quizForm) {
        quizForm.addEventListener('submit', function(e) {
            const questionCards = document.querySelectorAll('.question-card');
            let allAnswered = true;
            let firstUnanswered = null;

            questionCards.forEach(card => {
                const radios = card.querySelectorAll('input[type="radio"]');
                const answered = Array.from(radios).some(r => r.checked);

                if (!answered) {
                    allAnswered = false;
                    card.style.borderColor = 'var(--danger)';
                    card.style.boxShadow = '0 0 0 3px rgba(231, 76, 60, 0.1)';
                    if (!firstUnanswered) firstUnanswered = card;
                } else {
                    card.style.borderColor = '';
                    card.style.boxShadow = '';
                }
            });

            if (!allAnswered) {
                e.preventDefault();
                if (firstUnanswered) {
                    firstUnanswered.scrollIntoView({ behavior: 'smooth', block: 'center' });
                }
                showToast('Veuillez répondre à toutes les questions avant de soumettre.', 'warning');
                return;
            }

            // Confirm submission
            if (!confirm('Êtes-vous sûr de vouloir soumettre vos réponses ? Cette action est définitive.')) {
                e.preventDefault();
                return;
            }

            // Show loading state
            const submitBtn = document.getElementById('submitQuiz');
            if (submitBtn) {
                submitBtn.innerHTML = '<span class="loading"></span> Évaluation en cours...';
                submitBtn.disabled = true;
            }
        });
    }

    // ── Scroll Progress Indicator ───────────────────────────
    const questionCards = document.querySelectorAll('.question-card');
    if (questionCards.length > 0) {
        const progressText = document.createElement('div');
        progressText.style.cssText = `
            position: fixed;
            bottom: 24px;
            right: 24px;
            background: var(--primary-gradient);
            color: white;
            padding: 10px 18px;
            border-radius: var(--radius-full);
            font-size: 0.8125rem;
            font-weight: 600;
            box-shadow: var(--shadow-lg);
            z-index: 50;
            transition: all 0.3s ease;
        `;
        document.body.appendChild(progressText);

        function updateQuizProgress() {
            let answered = 0;
            questionCards.forEach(card => {
                const radios = card.querySelectorAll('input[type="radio"]');
                if (Array.from(radios).some(r => r.checked)) answered++;
            });
            progressText.textContent = `${answered} / ${questionCards.length} répondu${answered > 1 ? 'es' : ''}`;

            if (answered === questionCards.length) {
                progressText.style.background = 'var(--accent-gradient)';
            }
        }

        updateQuizProgress();
        document.querySelectorAll('input[type="radio"]').forEach(radio => {
            radio.addEventListener('change', updateQuizProgress);
        });
    }
});
