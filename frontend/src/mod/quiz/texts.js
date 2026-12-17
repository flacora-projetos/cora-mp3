// Corá MP3 Revival: every word the taste quiz shows, in Brazilian
// Portuguese (the mod's only language - kept out of the app's 14 locale
// files on purpose, so pulling upstream Downtify never conflicts here).
// The genre, decade and mood names come from the server's catalog
// (downtify/taste/catalog.py).

export const STEP_TEXT = {
  generos: {
    title: 'Quais estilos você curte?',
    hint: 'Marque quantos quiser. Os nomes embaixo de cada estilo são só exemplos.',
  },
  artistas: {
    title: 'Quem você mais gosta de ouvir?',
    hint: 'Procure pelo nome e toque para adicionar. Quanto mais artistas, melhores as sugestões.',
  },
  epocas: {
    title: 'De que época é a música que você mais ouve?',
    hint: 'Pode marcar mais de uma. Se tanto faz, é só seguir.',
  },
  clima: {
    title: 'Para que você costuma ouvir música?',
    hint: 'Isso ajuda a puxar mais para um lado ou para o outro.',
  },
  evitar: {
    title: 'O que você NÃO quer ouvir?',
    hint: 'Nada disso vai aparecer nas suas sugestões nem nos downloads automáticos.',
  },
  descoberta: {
    title: 'Quer receber músicas novas toda semana?',
    hint: 'O app escolhe músicas a partir das suas respostas e baixa direto na sua biblioteca. Só na sua.',
  },
}

export const TEXT = {
  pageTitle: 'Quiz de gosto musical',
  firstTime:
    'Antes de começar, conte um pouco do que você gosta. Leva uns 2 minutos.',
  stepOf: (n, total) => `Passo ${n} de ${total}`,
  next: 'Próximo',
  back: 'Voltar',
  finish: 'Concluir',
  later: 'Responder depois',
  national: 'Nacionais',
  international: 'Internacionais',
  examples: 'ex.:',
  needOneGenre: 'Escolha pelo menos um estilo para continuar.',
  searchArtist: 'Procurar artista',
  searchPlaceholder: 'Digite o nome de um artista',
  searching: 'Procurando artistas',
  noArtistFound: 'Nenhum artista encontrado com esse nome.',
  searchFailed: 'Não deu para procurar agora. Tente de novo em instantes.',
  yourArtists: 'Seus artistas',
  noArtistsYet: 'Nenhum artista escolhido ainda.',
  fromGenres: 'Sugestões pelos estilos que você marcou',
  remove: (name) => `Tirar ${name}`,
  add: (name) => `Adicionar ${name}`,
  avoidGenres: 'Estilos que você não quer',
  avoidArtists: 'Artistas que você não quer',
  avoidChosen: 'Bloqueados por você',
  avoidExplicit: 'Evitar músicas com palavrão (marcadas como explícitas)',
  autoLabel: 'Baixar músicas novas sozinho toda semana',
  autoHint:
    'Uma vez por semana o app coloca na fila as músicas escolhidas para você.',
  limitLabel: 'Quantas músicas por semana, no máximo',
  limitHint: 'De 1 a 50. Dá para mudar depois em Configurações.',
  saved: 'Pronto! Suas respostas foram salvas.',
  saveFailed: 'Não deu para salvar agora. Tente de novo.',
  loadFailed: 'Não deu para abrir o quiz agora.',
  // Suggestions page
  suggestionsTitle: 'Sugestões para você',
  suggestionsSubtitle:
    'Montadas a partir do seu quiz. Atualizam sozinhas uma vez por dia.',
  redoQuiz: 'Refazer quiz',
  refresh: 'Atualizar',
  runNow: 'Baixar as da semana agora',
  artistsTitle: 'Artistas para conhecer',
  songsTitle: 'Músicas escolhidas para você',
  because: (names) => `Porque você curte ${names.join(', ')}`,
  favourite: 'Você marcou no quiz',
  genre: 'Exemplo de um estilo que você curte',
  partial:
    'Alguns serviços de música não responderam; a lista pode estar menor que o normal.',
  noQuiz: 'Você ainda não respondeu o quiz',
  noQuizHint: 'Responda o quiz para ver sugestões feitas para você.',
  answerQuiz: 'Responder o quiz',
  noSongs: 'Nenhuma música nova para sugerir agora',
  noSongsHint: 'Tente marcar mais estilos ou artistas no quiz.',
  // Settings card
  settingsTitle: 'Quiz de gosto musical',
  settingsHint:
    'Suas respostas são só suas e guiam as sugestões e os downloads automáticos da sua biblioteca.',
  answeredOn: (date) => `Respondido em ${date}`,
  notAnswered: 'Ainda não respondido',
  seeSuggestions: 'Ver sugestões',
  answer: 'Responder',
  thisWeek: (n, limit) => `${n} de ${limit} músicas desta semana já na fila`,
  optionSaved: 'Preferência salva.',
  limitHintSettings: 'De 1 a 50 músicas.',
}

// What a "download now" run says, by the server's reason.
export const RUN_RESULT = {
  '': (n) =>
    n === 1
      ? '1 música nova foi para a fila.'
      : `${n} músicas novas foram para a fila.`,
  no_quiz: () => 'Responda o quiz primeiro.',
  limit_reached: () =>
    'O limite desta semana já foi atingido. Na próxima semana vem mais.',
  library_only: () =>
    'O app está no modo "só biblioteca": nada é baixado agora.',
  no_downloader: () => 'O baixador ainda está iniciando. Tente daqui a pouco.',
  nothing_new: () => 'Não achei músicas novas para você agora.',
}
