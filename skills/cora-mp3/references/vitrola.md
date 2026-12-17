# Vitrola and playback state

1. Set `data-brand="vitrola"` on the HTML root in `frontend/index.html` and `frontend/karaoke.html`. Preview with `?marca=vitrola` in a fresh tab. `frontend/src/brand/index.js` checks session storage before the HTML default. Use `brand/directions.js` under frontend/src for icon colors (brown #1b130d, amber #e8a92a, cream #f5e9d6).
2. Layer `frontend/src/styles/brands.css` over tokens.css. Preserve the grey and light variants and data-fase overrides for 63, 65, 67 and 69. Use Jost Variable for body text and tabular numbers, Fraunces Variable for display headings. Keep the paper grain subtle and controls legible.
3. In `frontend/src/components/shell/NowPlaying.vue` pass playing, time in seconds and duration to `frontend/src/brand/BrandSleeve.vue`. Slot the cover into the middle of a grooved black record. Place the sheen on a separate stationary layer. Reuse the record and label treatment from BrandMoment.vue for decorative artwork.
4. Bind the record angle to elapsed seconds times 200 degrees, rounded after multiplication. Seeking now moves the vinyl and pausing freezes it. Keep the SVG arm on its own pivot. Toggle is-down on .brand-tonearm from playing. The arm rotates from −4° to 24° so the stylus lands on the record. Keep the pivot fixed during resizing.
5. Use the shared durations and easings in tokens.css and transitions in motion.css. Preserve the reduced-motion rules in all three stylesheets. Suppress continuous rotation and show the play state immediately. Keep a visible play/pause control even when motion is disabled.

Check a paused track, play, seek, resume, missing artwork and a narrow screen. Repeat with reduced motion enabled. Inspect `frontend/src/__tests__/brand.test.js` for brand regressions.

## Set the visual direction

Start by implementing a square cover that can render without animation.
Load theme tokens before applying the brand overrides.
Use a fresh tab for the default and a separate tab for previews.
Clear the cora-marca session key when comparing two builds.

`frontend/src/brand/index.js:16`

```js
const PREVIEW_KEY = 'cora-marca'

function previewed() {
  try {
    const asked = new URLSearchParams(window.location.search).get('marca')
    if (asked) sessionStorage.setItem(PREVIEW_KEY, asked)
    return sessionStorage.getItem(PREVIEW_KEY)
  } catch {
    return null
  }
}

function pick() {
  if (typeof document === 'undefined') return DEFAULT_DIRECTION
  const root = document.documentElement
  if (!root?.dataset) return DEFAULT_DIRECTION
  const id = [previewed(), root.dataset.brand].find(
    (value) => value && Object.hasOwn(DIRECTIONS, value)
  )
  if (id && root.dataset.brand !== id) root.dataset.brand = id
  return id || DEFAULT_DIRECTION
}
```

An unregistered value must fall through to a known direction.
Set the permanent direction in both HTML entry points.
Generate matching icons using the theme recipe before packaging the app.

## Construct the palette

`frontend/src/styles/brands.css:340`

```css
:root[data-brand='vitrola'] {
  --c-bg: #1b130d;
  --c-side: #201812;
  --c-surface: #261e17;
  --c-surface-2: #2f261f;
  --c-raised: #3e352d;
  --c-line: #2c241d;
  --c-line-2: #332b23;
  --c-line-3: #423a31;
  --c-text: #f5e9d6;
  --c-text-2: #dbcfbe;
  --c-text-3: #c1b6a6;
```

Use background for the room, surface for raised panels and text for labels.
Keep primary action colors separate from the paper and sleeve.
Compare muted labels and focus rings on all three surfaces.
Scope every new variant to its brand or a preview can affect another theme.
Repeat for grey and light themes and for every supported phase.
Prefer semantic variables in components so phase changes propagate.

## Connect the sleeve

`frontend/src/components/shell/NowPlaying.vue:197`

```vue
              <BrandSleeve
                class="now-playing-cover mx-auto"
                :playing="player.isPlaying.value"
                :time="player.currentTime.value || 0"
                :duration="player.duration.value || 0"
              >
                <CoverArt
                  :src="track.hasCover ? track.cover : ''"
                  :name="track.album || track.title"
                  rounded="rounded-[20px]"
                  :letter-size="140"
                  :icon-size="72"
                  class="aspect-square w-full min-h-0 min-w-0"
                />
              </BrandSleeve>
```

Keep the artwork slot replaceable. A fallback belongs in the same slot.
Give the disc a circular clipping mask and keep the label centered.
Use a stationary highlight so the light source stays fixed as the label rotates.
Keep decorative SVG elements hidden from screen readers.
Disable pointer events on the arm or it can intercept a cover tap.

`frontend/src/brand/BrandSleeve.vue:4`

```vue
  <div v-if="direction === 'vitrola'" class="brand-turntable" data-brand-sleeve>
    <div class="brand-record" :style="{ rotate: `${spin}deg` }">
      <div class="brand-record-cover"><slot /></div>
    </div>
    <div class="brand-record brand-record-still" aria-hidden="true">
      <div class="brand-record-sheen" />
    </div>
    <svg
      class="brand-tonearm"
      :class="playing ? 'is-down' : ''"
      viewBox="0 0 100 100"
      aria-hidden="true"
    >
      <circle class="brand-tonearm-base" cx="92" cy="10" r="6.5" />
      <g class="brand-tonearm-arm">
```

`frontend/src/brand/BrandSleeve.vue:85`

```vue
const STEPS = 18
const PEAK_STEPS = 3
const turn = computed(() => Math.round(props.time * 24))
// 33⅓ turns a minute: 200 degrees a second.
const spin = computed(() => Math.round(props.time * 200))
const lit = computed(() =>
  props.duration
    ? Math.max(1, Math.round((props.time / props.duration) * STEPS))
    : 0
)
```

At 0.5 seconds the record angle is 100 degrees.
At 2.25 seconds it is 450 degrees. Seeking backward must reduce the angle.
Use playback time even when the display rounds seconds for human readers.
Avoid a separate animation timer that continues while buffering.
The alternate turn value belongs to another effect.

## Align the arm

`frontend/src/styles/brands.css:832`

```css
.brand-tonearm {
  position: absolute;
  inset: 0;
  width: 100%;
  height: 100%;
  overflow: visible;
  pointer-events: none;
}
.brand-tonearm-arm {
  transform-box: view-box;
  transform-origin: 92px 10px;
  rotate: -4deg;
  transition: rotate var(--dur-sheet) var(--ease-drawer);
}
.brand-tonearm.is-down .brand-tonearm-arm {
  rotate: 24deg;
}
```

The pivot in the view box coincides with the base circle.
Transforming the outer SVG would move the whole mechanism.
Inspect paused and playing screenshots at the same viewport width.
Compare the pivot location against the cover center after resizing.

`frontend/src/styles/brands.css:905`

```css
@media (prefers-reduced-motion: reduce) {
  .brand-record,
  .brand-record-sheen {
    rotate: none !important;
  }
}
```

Reduced motion should leave the playing state understandable from controls.
Verify computed styles as well as the inline rotation on the element.
A static disc can still receive updated time values.
Try missing artwork and a long album title at narrow width.
Make sure neither pushes playback controls below the usable viewport.
Compare the expanded player with the karaoke layout, which prioritizes text.

## Reproduce and check from the repository root

```sh
rg -n "vitrola|brand-tonearm|brand-record" frontend/src/styles/brands.css
npm --prefix frontend run build
npm --prefix frontend test -- src/__tests__/brand.test.js src/__tests__/playerControls.test.js
```

- `frontend/src/__tests__/brand.test.js`
- `frontend/src/__tests__/playerControls.test.js`
