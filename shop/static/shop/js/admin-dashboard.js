document.addEventListener('DOMContentLoaded', () => {
    const dashboard = document.querySelector('[data-order-updates-url]');
    if (dashboard) {
        const latestOrderId = Number(dashboard.dataset.latestOrderId);
        window.setInterval(async () => {
            try {
                const response = await fetch(dashboard.dataset.orderUpdatesUrl, {
                    cache: 'no-store',
                    credentials: 'same-origin',
                });
                if (!response.ok) {
                    throw new Error(`Order update check failed: ${response.status}`);
                }
                const data = await response.json();
                if (Number(data.latest_order_id) > latestOrderId) {
                    window.location.reload();
                }
            } catch (error) {
                console.error('Unable to check for new orders.', error);
            }
        }, 15000);
    }

    const track = document.querySelector('[data-order-track]');
    if (!track) return;

    const cards = Array.from(track.querySelectorAll('.order-card'));
    const previousButton = document.querySelector('[data-order-previous]');
    const nextButton = document.querySelector('[data-order-next]');
    const position = document.querySelector('[data-order-position]');
    if (!cards.length || !previousButton || !nextButton || !position) return;

    function currentIndex() {
        const trackLeft = track.getBoundingClientRect().left;
        const index = cards.findIndex(
            (card) => card.getBoundingClientRect().right > trackLeft + 8,
        );
        return Math.max(index, 0);
    }

    function updateControls() {
        const index = currentIndex();
        previousButton.disabled = index === 0;
        nextButton.disabled = index === cards.length - 1;
        position.textContent = `${index + 1} / ${cards.length}`;
    }

    function scrollToCard(index) {
        cards[index].scrollIntoView({
            behavior: 'smooth',
            block: 'nearest',
            inline: 'start',
        });
    }

    previousButton.addEventListener('click', () => {
        scrollToCard(Math.max(currentIndex() - 1, 0));
    });
    nextButton.addEventListener('click', () => {
        scrollToCard(Math.min(currentIndex() + 1, cards.length - 1));
    });
    track.addEventListener('scroll', updateControls, { passive: true });
    window.addEventListener('resize', updateControls);
    updateControls();
});
