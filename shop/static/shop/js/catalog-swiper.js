document.addEventListener('DOMContentLoaded', () => {
    document.querySelectorAll('[data-catalog-swiper]').forEach((swiper) => {
        const viewport = swiper.querySelector('[data-catalog-viewport]');
        const track = swiper.querySelector('[data-catalog-track]');
        const previousButton = swiper.querySelector('[data-catalog-previous]');
        const nextButton = swiper.querySelector('[data-catalog-next]');
        const positionLabel = swiper.querySelector('[data-catalog-position]');
        const slideCount = Number(swiper.dataset.slideCount);
        let position = Number(swiper.dataset.initialPosition);
        let touchStartX = null;
        let suppressClick = false;

        function setPosition(nextPosition) {
            position = nextPosition;
            track.dataset.position = String(position);
            track.style.transform = `translateX(-${position * 100}%)`;
            updateControls();
        }

        function updateControls() {
            const activeSlide = ((position - 1 + slideCount) % slideCount) + 1;
            positionLabel.textContent = `${activeSlide} / ${slideCount}`;
        }

        function move(step) {
            setPosition(position + step);
        }

        previousButton.addEventListener('click', () => move(-1));
        nextButton.addEventListener('click', () => move(1));
        track.addEventListener('transitionend', (event) => {
            if (event.target !== track) return;
            if (position === 0 || position === slideCount + 1) {
                const resetPosition = position === 0 ? slideCount : 1;
                track.style.transition = 'none';
                track.dataset.position = String(resetPosition);
                track.style.transform = `translateX(-${resetPosition * 100}%)`;
                void track.offsetWidth;
                track.style.transition = '';
                position = resetPosition;
                updateControls();
            }
        });
        viewport.addEventListener('touchstart', (event) => {
            touchStartX = event.changedTouches[0].clientX;
        }, { passive: true });
        viewport.addEventListener('touchend', (event) => {
            if (touchStartX === null) return;
            const difference = event.changedTouches[0].clientX - touchStartX;
            touchStartX = null;
            if (Math.abs(difference) < 45) return;
            suppressClick = true;
            move(difference < 0 ? 1 : -1);
            window.setTimeout(() => {
                suppressClick = false;
            }, 500);
        }, { passive: true });
        viewport.addEventListener('click', (event) => {
            if (!suppressClick) return;
            event.preventDefault();
            event.stopPropagation();
            suppressClick = false;
        }, true);
        track.addEventListener('keydown', (event) => {
            if (event.key !== 'ArrowLeft' && event.key !== 'ArrowRight') return;
            event.preventDefault();
            move(event.key === 'ArrowRight' ? 1 : -1);
        });

        if (slideCount <= 1) {
            previousButton.disabled = true;
            nextButton.disabled = true;
        }
        updateControls();
    });
});
