# Vue application shell

## Start with the entry point

Use the frontend package and lockfile from the checkout for a reproducible install.
For a new Vite project install Vue Router, VueUse, Axios and the Tailwind Vite plugin.
Configure the plugin and Vue support before porting the styles.
Keep the Vite root at frontend so /src imports resolve consistently.

`frontend/src/main.js:1`

```js
import { createApp } from 'vue'
import './brand'
import './brand/phase'
import App from './App.vue'
import router from './router/index'
import { localeReady } from './i18n'

import './index.css'
import './model/theme'

// Mounted once the saved language is in (a few kB, fetched on its own),
// so the first paint is already in it - English if it can't be fetched.
localeReady.finally(() => createApp(App).use(router).mount('#app'))
```

Initialize the brand before the first render to prevent a palette flash.
Keep the mount in finally so failed language loading cannot strand the page.
Place app-level session checks before personal content.

## Register a route

Start with an eager HomeView and a lazy feature view.
Use createWebHistory and serve the shell on direct navigation to a Vue path.
Keep API, invitation and media handlers above the static fallback.

`frontend/src/router/index.js:175`

```js
    path: '/quiz',
    name: 'TasteQuiz',
    component: () => import('/src/mod/quiz/TasteQuizView.vue'),
  },
  {
    path: '/quiz/sugestoes',
    name: 'TasteSuggestions',
    component: () => import('/src/mod/quiz/TasteSuggestionsView.vue'),
  },
```

Use route names for navigation and preserve redirects for old bookmarks.
Open /quiz/sugestoes directly after a production build.
The document must be HTML and the imported view must arrive as JavaScript.
An HTML response for a chunk usually means a stale build or incorrect base path.

## Preserve the shell

`frontend/src/components/shell/AppShell.vue:1`

```vue
<template>
  <SignIn v-if="auth.mustSignIn.value" />
  <div v-else class="flex min-h-dvh bg-bg text-fg">
    <RouteProgress />
    <SideNav class="hidden md:flex" />
    <div class="flex min-w-0 flex-1 flex-col">
      <TopBar />
      <main class="flex-1 pb-8">
        <RouterView v-slot="{ Component, route: viewRoute }">
          <Transition name="page" mode="out-in">
            <component
              v-if="policyLoaded && Component"
              :is="Component"
              :key="viewKey(viewRoute) + ':' + libraryOnly"
            />
            <!-- What the app may show is still being asked, or the first
                 page's code is still on its way: the shape of a page
                 instead of a blank one. -->
            <PageSkeleton v-else />
          </Transition>
        </RouterView>
```

The key lets policy changes recreate the active page.
Keep sign-in and policy loading distinct so protected data cannot flash.
Use the skeleton while policy or component code is pending.
Never infer authorization from a hidden navigation item.

`frontend/src/components/shell/AppShell.vue:25`

```vue
      <MiniPlayer
        class="sticky bottom-[calc(5.25rem+env(safe-area-inset-bottom))] z-40 mx-2 mb-2 md:bottom-5 md:mx-6 md:mb-5"
      />
      <div class="h-[calc(4.75rem+env(safe-area-inset-bottom))] md:hidden" />
    </div>
    <BottomNav class="md:hidden" />
    <!-- Loaded the first time it opens (or fetched ahead while idle). -->
    <NowPlaying v-if="nowPlayingWanted" />
    <ShortcutsDialog v-model:open="shortcutsOpen" />
    <UiToasts />
    <UiDialog />
```

Keep the bottom safe area clear on mobile.
Verify the last list item remains tappable with both bottom bars visible.
Keep dialogs and toast announcements mounted once.
Repeated navigation must not create additional key handlers or audio elements.

## Give each state a home

| Lifetime | Example | Cleanup |
| --- | --- | --- |
| Route | Query and selected tab | Abort stale requests |
| Application | model/player.js transport | Stop or reset at identity changes |
| Per track | model/lyrics.js cached promise | Evict failed reads |
| Browser preference | model/playerPrefs.js | Validate stored values |
| Server | Quiz and library access | Reload for the new principal |

Use model/api.js for shared calls and a small adapter for a self-contained feature.
The quiz keeps its own client. Preserve the configured backend and base URL.
Pass an abort signal to artist searches to avoid showing older responses.

`frontend/src/mod/quiz/api.js:7`

```js
const http = axios.create({
  baseURL: `${config.PROTOCOL}//${config.BACKEND}:${config.PORT}${config.BASEURL}`,
})
const BASE = '/api/me/taste-quiz'
const data = (response) => response.data

export const getQuiz = () => http.get(BASE).then(data)
export const saveQuiz = (body) => http.put(BASE, body).then(data)
export const answerLater = () => http.post(`${BASE}/later`).then(data)
export const setDiscovery = (body) =>
  http.patch(`${BASE}/discovery`, body).then(data)
export const searchArtists = (query, { signal } = {}) =>
  http.get(`${BASE}/artists`, { params: { query }, signal }).then(data)
export const getSuggestions = (refresh = false) =>
  http
    .get(`${BASE}/suggestions`, { params: refresh ? { refresh: true } : {} })
    .then(data)
export const runNow = () => http.post(`${BASE}/run`).then(data)
```

GET returns status, PUT accepts the full form, PATCH changes discovery options.
Handle request errors before rendering an empty recommendations list.
Disable duplicate submissions while the first save is pending.

## Keep translations lazy

`frontend/src/i18n/index.js:40`

```js
const loaders = import.meta.glob(['./locales/*.js', '!./locales/en.js'])
// What the mod adds to a language: `gaps` (keys its file still has in
// English) and `phrases` (English text without a key), by code.
const extraLoaders = import.meta.glob('./locales/mod/*.js')
const extras = shallowReactive({})
// The messages of every language loaded so far, by code.
const catalogs = shallowReactive({ [FALLBACK_LOCALE]: en })

const known = (code) => AVAILABLE_LOCALES.some((l) => l.code === code)

/** Fetch a language's messages (once); resolves to them, or null. */
export async function loadLocale(code) {
  if (catalogs[code]) return catalogs[code]
  const load = loaders[`./locales/${code}.js`]
  if (!load) return null
  const [messages, extra] = await Promise.all([
    load().then((module) => module.default),
    extraLoaders[`./locales/mod/${code}.js`]?.(),
  ])
  if (extra) extras[code] = extra
  catalogs[code] = messages
  return messages
}
```

Use t for keys and say for server phrases. Keep data values intact.
Await setLocale in tests and inspect a failed language chunk.
See [Portuguese](portuguese.md) for overlay precedence.

## Build loading and visual states

Start with components/ui/UiSkeleton.vue and match the final block's dimensions.
Use UiSkeletonRows for lists, UiPanelSkeleton for panels and PageSkeleton for navigation.
Announce loading once on the container and hide decorative shapes.

`frontend/src/components/ui/UiSkeleton.vue:5`

```vue
  <div
    class="skeleton rounded-control"
    :class="glass ? 'skeleton-glass' : ''"
    aria-hidden="true"
  />
</template>

<script setup>
defineProps({
  // On the dark Now playing screen instead of the page's surface.
  glass: { type: Boolean, default: false },
})
```

Use semantic variables from tokens.css to make theme switches inexpensive.
Apply direction-specific changes through brands.css and shared effects through motion.css.

`frontend/src/styles/tokens.css:12`

```css
:root {
  color-scheme: dark;
  --c-bg: #0b0c0e;
  --c-side: #0f1012;
  --c-surface: #141518;
  --c-surface-2: #1a1b1f;
  --c-raised: #25262b;
  --c-line: #1c1d21;
  --c-line-2: #1f2025;
```

`frontend/src/styles/motion.css:433`

```css
@media (prefers-reduced-motion: reduce) {
  .skeleton::after {
    display: none;
  }
  .progress-indeterminate {
    width: 100%;
    animation: none;
    opacity: 0.4;
  }
}
```

Check slow loading, successful emptiness, retryable failure and populated data.
Try keyboard navigation while a lazy route resolves and after the transition.
Enable reduced motion and confirm the loading state remains understandable.
Inspect the built output before serving it through FastAPI.

## Reproduce and check from the repository root

```sh
npm --prefix frontend ci
npm --prefix frontend run build
npm --prefix frontend run dev
# Run tests in a second terminal.
npm --prefix frontend test -- src/__tests__/i18n.test.js src/__tests__/tasteQuiz.test.js src/__tests__/playerControls.test.js src/__tests__/brand.test.js
```

- `frontend/src/__tests__/i18n.test.js`
- `frontend/src/__tests__/tasteQuiz.test.js`
- `frontend/src/__tests__/playerControls.test.js`
- `frontend/src/__tests__/brand.test.js`
