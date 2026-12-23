import { useMemo, useRef, useState } from 'react';
import { money } from './api.js';

export default function ProductSwiper({ products, onAdd, busy }) {
  const slides = useMemo(() => {
    const groups = [];
    for (let index = 0; index < products.length; index += 2) {
      groups.push(products.slice(index, index + 2));
    }
    return groups;
  }, [products]);
  const slideCount = slides.length;
  const initialPosition = 1;
  const [position, setPosition] = useState(initialPosition);
  const [animated, setAnimated] = useState(true);
  const positionRef = useRef(initialPosition);
  const touchStartX = useRef(null);
  const suppressClick = useRef(false);

  function move(step) {
    const nextPosition = positionRef.current + step;
    positionRef.current = nextPosition;
    setPosition(nextPosition);
  }

  function finishTransition(event) {
    if (event.target !== event.currentTarget) return;
    if (positionRef.current !== 0 && positionRef.current !== slideCount + 1) return;

    const resetPosition = positionRef.current === 0 ? slideCount : 1;
    positionRef.current = resetPosition;
    setAnimated(false);
    setPosition(resetPosition);
    window.requestAnimationFrame(() => {
      window.requestAnimationFrame(() => setAnimated(true));
    });
  }

  function finishTouch(event) {
    if (touchStartX.current === null) return;
    const difference = event.changedTouches[0].clientX - touchStartX.current;
    touchStartX.current = null;
    if (Math.abs(difference) < 45) return;

    suppressClick.current = true;
    move(difference < 0 ? 1 : -1);
    window.setTimeout(() => {
      suppressClick.current = false;
    }, 500);
  }

  function suppressSwipedClick(event) {
    if (!suppressClick.current) return;
    event.preventDefault();
    event.stopPropagation();
    suppressClick.current = false;
  }

  const loopedSlides = slideCount
    ? [slides[slideCount - 1], ...slides, slides[0]]
    : [];
  const activeSlide = slideCount
    ? ((position - 1 + slideCount) % slideCount) + 1
    : 0;

  return (
    <section className="product-swiper">
      <div className="product-swiper-toolbar">
        <span className="swiper-position" aria-live="polite">
          {activeSlide} / {slideCount}
        </span>
        <button
          className="swiper-button"
          aria-label="Oldingi mahsulotlar"
          onClick={() => move(-1)}
        >
          ←
        </button>
        <button
          className="swiper-button"
          aria-label="Keyingi mahsulotlar"
          onClick={() => move(1)}
        >
          →
        </button>
      </div>
      <div className="product-swiper-viewport">
        <div
          className={`product-swiper-track${animated ? ' is-animated' : ''}`}
          style={{ transform: `translateX(-${position * 100}%)` }}
          tabIndex="0"
          aria-label="Mahsulotlar karuseli"
          onTouchStart={(event) => {
            touchStartX.current = event.changedTouches[0].clientX;
          }}
          onTouchEnd={finishTouch}
          onClickCapture={suppressSwipedClick}
          onTransitionEnd={finishTransition}
        >
          {loopedSlides.map((slide, index) => (
            <div className="product-slide" key={index}>
              {slide.map((product) => (
                <article className="product-card" key={product.id}>
                  <div className="product-art">{product.emoji}</div>
                  <span className="category">{product.category_label}</span>
                  <h3>{product.name}</h3>
                  <p className="muted description">{product.description}</p>
                  <div className="product-bottom">
                    <strong>{money(product.price)} <small>/ {product.unit}</small></strong>
                    <button
                      className="add-button"
                      disabled={!Number(product.stock) || busy}
                      onClick={() => onAdd(product.id)}
                    >
                      +
                    </button>
                  </div>
                  <small className="stock">Omborda: {product.stock} {product.unit}</small>
                </article>
              ))}
            </div>
          ))}
        </div>
      </div>
    </section>
  );
}
