<script setup>
import { computed, ref, nextTick } from 'vue';
import { money } from './api.js';

const props = defineProps({
  products: { type: Array, required: true },
  onAdd: { type: Function, required: true },
  busy: { type: Boolean, default: false },
});

const slides = computed(() => {
  const grouped = [];
  for (let index = 0; index < props.products.length; index += 2) {
    grouped.push(props.products.slice(index, index + 2));
  }
  return grouped;
});
const position = ref(1);
const animated = ref(true);
const touchStartX = ref(null);
const suppressClick = ref(false);
const activeSlide = computed(() => {
  const count = slides.value.length;
  return count ? ((position.value - 1 + count) % count) + 1 : 0;
});
function move(step) {
  position.value += step;
}

function finishTransition(event) {
  if (event.target !== event.currentTarget) return;
  const count = slides.value.length;
  if (position.value !== 0 && position.value !== count + 1) return;

  position.value = position.value === 0 ? count : 1;
  animated.value = false;
  nextTick(() => {
    requestAnimationFrame(() => {
      animated.value = true;
    });
  });
}

function finishTouch(event) {
  if (touchStartX.value === null) return;
  const difference = event.changedTouches[0].clientX - touchStartX.value;
  touchStartX.value = null;
  if (Math.abs(difference) < 45) return;

  suppressClick.value = true;
  move(difference < 0 ? 1 : -1);
  window.setTimeout(() => {
    suppressClick.value = false;
  }, 500);
}

function suppressSwipedClick(event) {
  if (!suppressClick.value) return;
  event.preventDefault();
  event.stopPropagation();
  suppressClick.value = false;
}

</script>

<template>
  <section class="product-swiper">
    <div class="product-swiper-toolbar">
      <span class="swiper-position" aria-live="polite">{{ activeSlide }} / {{ slides.length }}</span>
      <button class="swiper-button" aria-label="Oldingi mahsulotlar" @click="move(-1)">←</button>
      <button class="swiper-button" aria-label="Keyingi mahsulotlar" @click="move(1)">→</button>
    </div>
    <div class="product-swiper-viewport">
      <div
        class="product-swiper-track"
        :class="{ 'is-animated': animated }"
        :style="{ transform: `translateX(-${position * 100}%)` }"
        tabindex="0"
        aria-label="Mahsulotlar karuseli"
        @touchstart="touchStartX = $event.changedTouches[0].clientX"
        @touchend="finishTouch"
        @click.capture="suppressSwipedClick"
        @transitionend="finishTransition"
      >
        <div v-for="(slide, index) in [slides[slides.length - 1], ...slides, slides[0]]" :key="index" class="product-slide">
          <article v-for="product in slide" :key="product.id" class="product-card">
            <div class="product-art">{{ product.emoji }}</div>
            <span class="category">{{ product.category_label }}</span>
            <h3>{{ product.name }}</h3>
            <p class="muted description">{{ product.description }}</p>
            <div class="product-bottom">
              <strong>{{ money(product.price) }} <small>/ {{ product.unit }}</small></strong>
              <button class="add-button" :disabled="!Number(product.stock) || busy" @click="onAdd(product.id)">+</button>
            </div>
            <small class="stock">Omborda: {{ product.stock }} {{ product.unit }}</small>
          </article>
        </div>
      </div>
    </div>
  </section>
</template>
