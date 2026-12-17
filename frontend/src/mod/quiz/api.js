// Corá MP3 Revival: the taste quiz's calls (downtify/web/routes/taste.py).
// Its own client rather than new entries in model/api.js, so pulling
// upstream Downtify never conflicts here; same base URL and cookies.
import axios from 'axios'
import config from '/src/config.js'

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
