// Corá MP3 Revival: what upstream's pt-BR.js doesn't cover. Fetched
// together with that file (see ../../index.js).

// Messages pt-BR.js still carries in English, by key. Each one is only
// used while pt-BR.js has the very same text as en.js: a translation
// added there wins by itself.
export const gaps = {
  'downloadPolicy.block': 'Parar de baixar',
  'downloadPolicy.blocked': 'Downloads suspensos para esta música.',
  'downloadPolicy.confirm': 'Suspender os downloads desta música?',
  'downloadPolicy.confirmHelp':
    'Novas tentativas serão bloqueadas. Um download compartilhado que já começou pode terminar. Os arquivos existentes não são apagados.',
  'downloadPolicy.exclusions': 'Músicas suspensas',
  'downloadPolicy.empty': 'Nenhuma música suspensa.',
  'downloadPolicy.resume': 'Permitir de novo',
  'downloadPolicy.timeout': 'Tempo limite de tentativas atingido',
  'downloadPolicy.manual': 'Suspensa manualmente',
  'downloadPolicy.error': 'Não foi possível mudar a suspensão.',
  'downloadPolicy.alreadyActive':
    'Já existe uma tentativa em andamento para esta música.',
  'downloadPolicy.budget': 'Limite total de tentativas',
  'downloadPolicy.budgetHelp':
    'Suspende a música sozinho depois desse tempo somado de tentativas. O intervalo entre elas não conta. 0 desliga o limite.',
  'playlistNames.restore': 'Restaurar o nome original',
  'libraryOnly.title': 'Modo só biblioteca',
  'libraryOnly.active':
    'Só as músicas da biblioteca do servidor estão disponíveis.',
  'libraryOnly.enable': 'Usar só a biblioteca',
  'libraryOnly.hint':
    'A busca e as músicas similares usam a sua biblioteca. Músicas de fora, prévias, downloads e monitoramentos automáticos ficam desligados.',
  'libraryOnly.serverHint':
    'Vale para todas as contas, navegadores e apps Android. Espere as tarefas externas terminarem antes de ligar. O celular ainda precisa de acesso ao servidor, a não ser que as músicas estejam baixadas.',
  'libraryOnly.empty':
    'Nenhuma música encontrada na biblioteca a que você tem acesso.',
  'libraryOnly.similar':
    'Músicas similares pelas tags salvas na biblioteca. Nenhum serviço externo é consultado.',
  'externalPlaylistImport.open': 'Importar playlists das pastas',
  'externalPlaylistImport.title': 'Playlists nas suas pastas de música',
  'externalPlaylistImport.hint':
    'Escolha as playlists para adicionar, até 50 por vez. Só entram as músicas disponíveis. Os arquivos originais e o áudio nunca são alterados.',
  'externalPlaylistImport.loading': 'Procurando arquivos de playlist…',
  'externalPlaylistImport.empty':
    'Nenhum arquivo de playlist M3U ou M3U8 nas pastas adicionadas.',
  'externalPlaylistImport.counts':
    '{count} disponíveis · {missing} indisponíveis · {duplicates} repetidas',
  'externalPlaylistImport.existing': 'Já adicionada como {name}',
  'externalPlaylistImport.preview': 'Ver as 30 primeiras músicas',
  'externalPlaylistImport.truncated':
    'A busca chegou ao limite; esta lista está incompleta.',
  'externalPlaylistImport.add': 'Adicionar as playlists escolhidas ({count})',
  'externalPlaylistImport.result':
    '{added} adicionadas · {existing} já existiam · {failed} precisam de nova prévia ou não puderam ser importadas',
  'upgrade.chooseRecording': 'Escolher uma gravação do Deezer',
  'upgrade.chooseRecordingHint':
    'Confira a gravação exata quando as tags antigas do álbum não batem. O artista e o título completo ainda precisam bater.',
  'upgrade.recordingLink': 'Link da faixa no Deezer',
  'upgrade.previewRecording': 'Prévia',
  'upgrade.recordingReviewHint':
    'Confira o álbum e a duração. Isso prepara a verificação de uma só música; a troca só começa depois que você confirmar.',
  'upgrade.analyzeRecording': 'Analisar esta escolha',
  'upgrade.recordingPreviewFailed':
    'Não foi possível mostrar a prévia desta faixa do Deezer.',
  'upgrade.replacementRescan':
    'As opções mudaram: verifique de novo antes de começar.',
  'upgrade.deemixTitle': 'Substituir gravações com o Deemix',
  'upgrade.replaceAudio': 'Usar gravações verificadas do Deemix',
  'upgrade.replaceAudioHint':
    'Exige artista, título e álbum exatos. As músicas ficam na pasta do Deemix. Em caso de dúvida, o original não é tocado. Esta verificação troca o áudio em vez de refazer as tags.',
  'upgrade.deleteOriginals':
    'Remover o áudio antigo do Downtify depois de importar',
  'upgrade.deleteOriginalsHint':
    'Remove cada original verificado só depois de atualizar playlists, curtidas e referências de reprodução. Arquivos externos e auxiliares nunca são removidos.',
  'upgrade.replacementProgress':
    'Aguardando publicação ou limpeza: {pending}. Cópias antigas removidas: {removed}. Originais mantidos: {kept}.',
  'upgrade.audio': 'Gravações do Deemix',
  'upgrade.audioHint':
    'Confere a duração no catálogo e o áudio antes de atualizar playlists e remover uma cópia antiga.',
  'settings.deemixHint':
    'Baixa do seu próprio servidor Deemix. A qualidade pedida depende do plano da conta Deezer.',
  'settings.deemixEnabled': 'Usar o Deemix',
  'settings.deemixInPlace':
    'Mantém áudio, capas e letras na pasta compartilhada do Deemix, sem reescrever as tags. Configure o arquivo ARL privado no servidor; não cole ele aqui.',
  'settings.deemixUrl': 'Endereço do servidor Deemix',
  'settings.deemixRemote': 'Pasta de downloads dentro do Deemix',
  'settings.deemixLocal':
    'A mesma pasta dentro do Downtify (pode ser só leitura)',
  'settings.deemixQuality': 'Qualidade do áudio',
  'settings.test.connection_not_deemix':
    'O servidor não é uma instância compatível do Deemix.',
  'settings.test.quality_unavailable':
    'A conta Deezer não consegue tocar na qualidade pedida.',
  'settings.primaryLibrary': 'Pasta principal da biblioteca',
  'settings.primaryLibraryHint':
    'Dá preferência a esta pasta quando artista, música e álbum batem. Os arquivos e caminhos de playlists salvos são mantidos; nada é apagado.',
}

// English text that has no key: what the server answers with, and the
// few labels upstream wrote straight into a component. `{…}` stands for
// any text and is carried over. First exact, then in this order.
//
// Left out on purpose, as the code compares them and has its own
// translated message: 'Wrong username or password' (SignIn.vue) and the
// ListenBrainz token errors (ListenBrainzSettings.vue).
export const phrases = {
  // ── Labels written in components ──
  'Edit metadata': 'Editar informações',
  'Changes affect the shared library (1 track).':
    'As mudanças valem para a biblioteca compartilhada (1 música).',
  'Changes affect the shared library ({n} tracks).':
    'As mudanças valem para a biblioteca compartilhada ({n} músicas).',
  'Select the fields to change. An empty value clears the tag.':
    'Marque os campos que quer mudar. Um valor vazio apaga a informação.',
  Clear: 'Limpar',
  Yes: 'Sim',
  No: 'Não',
  Close: 'Fechar',
  Save: 'Salvar',
  Title: 'Título',
  Artist: 'Artista',
  Album: 'Álbum',
  'Album artist': 'Artista do álbum',
  'Track number': 'Número da faixa',
  'Release date': 'Data de lançamento',
  Genre: 'Gênero',
  Explicit: 'Conteúdo explícito',
  Compilation: 'Coletânea',
  'Select at least one field.': 'Marque pelo menos um campo.',
  'Some tracks are no longer available. Reload and try again.':
    'Algumas músicas não estão mais disponíveis. Recarregue e tente de novo.',
  'Could not save metadata.': 'Não foi possível salvar as informações.',
  '{failed} of {total} tracks failed: {reasons}':
    '{failed} de {total} músicas falharam: {reasons}',
  'Untitled episode': 'Episódio sem título',
  'Search failed': 'A busca falhou',
  failed: 'Algo deu errado. Tente de novo.',
  error: 'Algo deu errado. Tente de novo.',

  // ── The browser and the connection ──
  'Network Error': 'Sem conexão com o servidor. Tente de novo.',
  'Request aborted': 'A conexão foi interrompida. Tente de novo.',
  'timeout of {ms}ms exceeded': 'O servidor demorou demais para responder.',
  'Request failed with status code {code}':
    'O servidor não conseguiu responder (erro {code}). Tente de novo.',
  'Internal Server Error': 'O servidor teve um erro. Tente de novo.',
  'Not Found': 'Não encontrado',
  'Method Not Allowed': 'Pedido não permitido',

  // ── Download progress ──
  Downloading: 'Baixando',
  Converting: 'Convertendo',
  Done: 'Pronto',
  Queued: 'Na fila',
  'Checking audio': 'Conferindo o áudio',
  'Copying tags': 'Copiando as informações',
  'Trying next source': 'Tentando a próxima fonte',
  'Already downloaded': 'Já baixada',
  'Kept: audio replaced by hand': 'Mantida: áudio trocado à mão',
  searching: 'procurando',
  downloading: 'baixando',
  queued: 'na fila',
  'queued ({n})': 'na fila ({n})',
  'slskd · {state}': 'slskd · {state}',
  'Replacing audio': 'Trocando o áudio',

  // ── Download errors ──
  'Watch download failed': 'O download do monitoramento falhou',
  'Artist release download or validation failed':
    'O lançamento do artista não baixou ou não passou na conferência',
  '"{name}" has explicit content and YouTube only serves it to a signed-in adult account. Upload a YouTube cookies.txt in Settings > YouTube cookies to download it.':
    '“{name}” tem conteúdo explícito e o YouTube só libera para uma conta adulta conectada. Para baixar, um admin precisa enviar um cookies.txt em Configurações > Cookies do YouTube.',
  '"{name}" is age-restricted on YouTube and the configured cookies file was not accepted. Export a fresh cookies.txt while logged into a YouTube account that has completed Google\'s age verification, then upload it again in Settings > YouTube cookies.':
    '“{name}” tem restrição de idade no YouTube e os cookies configurados não foram aceitos. Um admin precisa enviar um cookies.txt novo, de uma conta com idade verificada, em Configurações > Cookies do YouTube.',
  '"{name}" is {duration} long; tracks over {limit} are not downloaded':
    '“{name}” tem {duration}; músicas com mais de {limit} não são baixadas',
  'YouTube served "{name}" as damaged audio in every format tried (last one: {reason}), so nothing was kept. Try again later, or force another audio source.':
    'O YouTube entregou “{name}” com áudio defeituoso em todos os formatos, então nada foi salvo. Tente mais tarde ou escolha outra fonte de áudio.',
  '"{name}" only streams a 30-second preview on SoundCloud (a SoundCloud Go+ track).':
    '“{name}” só tem uma prévia de 30 segundos no SoundCloud.',
  'The audio downloaded for "{name}" could not be read':
    'Não foi possível ler o áudio baixado de “{name}”',
  'Could not find {source} for {name}':
    'Não encontramos {name} para baixar ({source})',
  'damaged audio: {reason}': 'áudio defeituoso: {reason}',
  '{file} is in a format to avoid': '{file} está num formato a evitar',
  'ffmpeg or ffprobe is not installed':
    'O servidor está sem o ffmpeg, que converte o áudio',
  'Could not tag imported slskd file; source retained':
    'Não foi possível gravar as informações no arquivo do slskd; o original foi mantido',
  'Imported slskd file failed verification; source retained':
    'O arquivo do slskd não passou na conferência; o original foi mantido',
  'A different recording occupies the requested release path':
    'Já existe outra gravação no lugar desse lançamento',
  '{a}Sign in to confirm you{b}re not a bot{c}':
    'O YouTube desconfiou do servidor e pediu login. Tente mais tarde.',
  '{a}Sign in to confirm your age{b}':
    'O YouTube pede uma conta com idade verificada para este vídeo.',
  '{a}Requested format is not available{b}':
    'O YouTube não ofereceu um formato de áudio que dê para baixar.',
  '{a}Private video{b}': 'Este vídeo é privado no YouTube.',
  '{a}Video unavailable{b}': 'Este vídeo não está disponível no YouTube.',
  '{a}This video is not available{b}':
    'Este vídeo não está disponível no YouTube.',
  '{a}HTTP Error 403{b}': 'O YouTube recusou o download. Tente mais tarde.',
  '{a}HTTP Error 429{b}': 'O YouTube recebeu pedidos demais. Tente mais tarde.',
  'The page needs to be reloaded.':
    'O YouTube não respondeu direito. Tente de novo.',
  'artist or track is required': 'Informe o artista ou a música',
  'No match on YouTube Music for {label}':
    'Nada encontrado no YouTube Music para {label}',
  'YouTube Music answered with an unreadable reply':
    'O YouTube Music deu uma resposta que não dá para ler',
  'YouTube Music did not answer: {reason}': 'O YouTube Music não respondeu',
  'No YouTube Music artist found for {name}: {hint}':
    'Nenhum artista do YouTube Music encontrado para {name}. Cole o link da página do artista.',
  'No YouTube Music artist is named exactly {name}: {hint}':
    'Nenhum artista do YouTube Music se chama exatamente {name}. Cole o link da página do artista.',
  'No YouTube Music artist found for {name}':
    'Nenhum artista do YouTube Music encontrado para {name}',
  'Not a SoundCloud track URL': 'Este não é o link de uma faixa do SoundCloud',
  'SoundCloud track metadata is unavailable':
    'As informações desta faixa do SoundCloud não estão disponíveis',
  'Downloader not ready': 'O servidor ainda está iniciando. Tente de novo.',
  'Unsupported URL': 'Este link não é aceito',
  'Invalid URL': 'Link inválido',
  'Unsupported entity type: {kind}': 'Este tipo de link não é aceito ({kind})',
  'Only Spotify track URLs are supported here':
    'Aqui só vale link de música do Spotify',
  'Only single YouTube video URLs are supported here':
    'Aqui só vale link de um único vídeo do YouTube',
  'Only Deezer track URLs are supported here':
    'Aqui só vale link de música do Deezer',
  'Only YouTube Music album/browse URLs are supported here':
    'Aqui só vale link de álbum do YouTube Music',
  'Only YouTube Music album links work here':
    'Aqui só vale link de álbum do YouTube Music',
  'No valid songs in batch': 'Nenhuma música válida para baixar',
  'Failed to fetch playlist from Spotify':
    'Não foi possível ler a playlist no Spotify',

  // ── Music services ──
  'Spotify entity not found in embed payload':
    'O Spotify não encontrou esse item',
  'Spotify embed payload not found': 'O Spotify não respondeu como esperado',
  'Spotify embed fetch did not run': 'O Spotify não respondeu',
  'Unsupported Spotify entity type: {kind}':
    'Este tipo de link do Spotify não é aceito ({kind})',
  'No anonymous Spotify token':
    'O Spotify não liberou o acesso. Tente de novo.',
  'Not a Spotify URL': 'Este não é um link do Spotify',
  'Spotify search failed': 'A busca no Spotify falhou',
  'Could not reach Deezer': 'Não foi possível acessar o Deezer',
  'Deezer sent an unexpected answer': 'O Deezer deu uma resposta inesperada',
  'Deezer refused the request': 'O Deezer recusou o pedido',
  'Could not fetch artist info from Deezer':
    'Não foi possível buscar os dados do artista no Deezer',
  'Deezer has no biography for this artist':
    'O Deezer não tem biografia deste artista',
  'Could not reach Apple Music': 'Não foi possível acessar o Apple Music',
  'Could not fetch artist info from Apple Music':
    'Não foi possível buscar os dados do artista no Apple Music',
  'Could not fetch artwork from Apple Music':
    'Não foi possível buscar a imagem no Apple Music',
  'Apple Music has no biography for this artist in this language':
    'O Apple Music não tem biografia deste artista neste idioma',
  'No matching artist found on Apple Music or Deezer':
    'Artista não encontrado no Apple Music nem no Deezer',
  'No Spotify artist id': 'Este artista não tem página do Spotify salva',
  'No Spotify artist saved for this artist':
    'Este artista não tem página do Spotify salva',
  'Could not reach MusicBrainz': 'Não foi possível acessar o MusicBrainz',
  'MusicBrainz is busy; try again later':
    'O MusicBrainz está ocupado; tente mais tarde',
  'MusicBrainz refused the request ({code})':
    'O MusicBrainz recusou o pedido ({code})',
  'MusicBrainz sent an unexpected answer':
    'O MusicBrainz deu uma resposta inesperada',
  'MusicBrainz sent an unreadable answer':
    'O MusicBrainz deu uma resposta que não dá para ler',
  'MusicBrainz has no such artist': 'O MusicBrainz não tem esse artista',
  'ListenBrainz has no such playlist': 'O ListenBrainz não tem essa playlist',
  'That playlist is private': 'Essa playlist é privada',
  'ListenBrainz answered {code}': 'O ListenBrainz respondeu com erro {code}',
  'ListenBrainz is not ready yet':
    'O ListenBrainz ainda não está pronto. Tente de novo.',
  'AcoustID is busy; try again later':
    'O AcoustID está ocupado; tente mais tarde',
  'Could not reach AcoustID': 'Não foi possível acessar o AcoustID',
  'Could not fingerprint the file':
    'Não foi possível analisar o som do arquivo',
  'AcoustID accepted the key': 'O AcoustID aceitou a chave',
  'AcoustID refused the API key': 'O AcoustID recusou a chave',
  'That does not look like an API key': 'Isso não parece uma chave de API',
  'No API key is saved': 'Nenhuma chave salva',
  'Could not save the key': 'Não foi possível salvar a chave',

  // ── Playing ──
  'Not a YouTube video id': 'Este não é um vídeo do YouTube',
  'YouTube answered with an unreadable reply':
    'O YouTube deu uma resposta que não dá para ler',
  'YouTube did not answer: {reason}': 'O YouTube não respondeu',
  'This track is age-restricted on YouTube: upload a YouTube cookies.txt in Settings > YouTube cookies to stream it.':
    'Esta música tem restrição de idade no YouTube. Para tocar, um admin precisa enviar um cookies.txt em Configurações > Cookies do YouTube.',
  'YouTube gave nothing to stream for this track':
    'O YouTube não liberou esta música para tocar',
  'YouTube could not provide the audio: {reason}':
    'O YouTube não conseguiu entregar o áudio',
  'YouTube gave no file for this video':
    'O YouTube não entregou o arquivo deste vídeo',
  'Streaming is not ready yet':
    'O servidor ainda está iniciando. Tente de novo.',
  'ffmpeg is not available':
    'O servidor está sem o ffmpeg, que converte o áudio',
  'Unsupported format or bitrate': 'Formato ou qualidade não aceitos',
  'Transcoding failed': 'A conversão do áudio falhou',
  'Transcoding is not available': 'A conversão de áudio não está disponível',
  'No such player': 'Esse aparelho não está mais tocando',
  'Music videos are not ready yet':
    'Os clipes ainda não estão prontos. Tente de novo.',
  'Video previews are not ready yet':
    'As prévias de vídeo ainda não estão prontas. Tente de novo.',
  'No music video': 'Sem clipe',
  'No song matches this music video': 'Nenhuma música combina com este clipe',
  "Only an admin can replace a song's music video":
    'Só um admin pode trocar o clipe de uma música',
  'This song has no time-synced lyrics':
    'Esta música não tem letra sincronizada',
  'Could not rewrite the lyrics': 'Não foi possível regravar a letra',

  // ── Accounts and access ──
  'This needs an admin': 'Só um admin pode fazer isso',
  'Admins only': 'Só para admins',
  'Sign in required': 'É preciso entrar com usuário e senha',
  'Sign-in is not ready': 'O servidor ainda está iniciando. Tente de novo.',
  'Too many attempts. Try again later.':
    'Tentativas demais. Espere alguns minutos e tente de novo.',
  'The current password is wrong': 'A senha atual está errada',
  'You cannot delete your own account': 'Você não pode apagar a sua conta',
  'Accounts are turned off (DOWNTIFY_DISABLE_AUTH)':
    'As contas estão desligadas no servidor',
  'Sign-in is turned off (DOWNTIFY_DISABLE_AUTH)':
    'O login está desligado no servidor',
  'Password sign-in is turned off (DOWNTIFY_DISABLE_LOCAL_LOGIN)':
    'O login com senha está desligado no servidor',
  'Usernames are 3 to 32 letters, digits, dots, dashes or underscores':
    'O nome de usuário precisa ter de 3 a 32 letras, números, pontos, traços ou sublinhados',
  'Use at least {n} characters': 'Use pelo menos {n} caracteres',
  'That password is too long': 'Essa senha é longa demais',
  'Unknown role': 'Tipo de conta desconhecido',
  'That username is taken': 'Esse nome de usuário já existe',
  'The last admin cannot be deleted': 'O último admin não pode ser apagado',
  'The last admin must stay an admin': 'O último admin precisa continuar admin',
  'User not found': 'Usuário não encontrado',
  'No such user': 'Usuário não encontrado',
  'No such account': 'Conta não encontrada',
  'Unknown account': 'Conta não encontrada',
  'Unknown user {name}': 'Usuário não encontrado: {name}',
  'Only your own account': 'Só a sua própria conta',
  'Device not found': 'Aparelho não encontrado',
  'Pairing not found': 'Conexão do app não encontrada',
  'Wrong or expired pairing code': 'Código de conexão errado ou vencido',
  'Identity provider is unavailable':
    'O provedor de identidade não está disponível',
  'A quota is a number of bytes': 'O limite precisa ser um número',
  'A quota must be more than 0 bytes': 'O limite precisa ser maior que zero',
  'That quota is too large': 'Esse limite é grande demais',
  'Quotas are not ready': 'O servidor ainda está iniciando. Tente de novo.',
  'The Subsonic API is turned off': 'Os apps Subsonic estão desligados',

  // ── Library and files ──
  'Library not ready': 'A biblioteca ainda está carregando. Tente de novo.',
  'Likes not ready': 'As curtidas ainda estão carregando. Tente de novo.',
  'Library visibility is not ready':
    'A biblioteca ainda está carregando. Tente de novo.',
  'Discover store not ready':
    'As descobertas ainda estão carregando. Tente de novo.',
  'File not found': 'Arquivo não encontrado',
  'File not found: {file}': 'Arquivo não encontrado: {file}',
  'Not a library file': 'Este arquivo não é da biblioteca',
  'Track not found': 'Música não encontrada',
  'No such track': 'Música não encontrada',
  'No such file': 'Arquivo não encontrado',
  'Song not found': 'Música não encontrada',
  'Song not found in the library': 'Música não encontrada na biblioteca',
  'Track not in the library: {file}':
    'Esta música não está na biblioteca: {file}',
  'This album is not in your library': 'Este álbum não está na sua biblioteca',
  'Album not found or has no tracks': 'Álbum não encontrado ou sem músicas',
  'Invalid path': 'Caminho inválido',
  'Empty path': 'Caminho vazio',
  'Cannot delete more than {n} files in one request':
    'Não dá para apagar mais de {n} arquivos de uma vez',
  'Cannot archive more than {n} files in one request':
    'Não dá para juntar mais de {n} arquivos num ZIP',
  'No files selected': 'Nenhum arquivo escolhido',
  'No files found': 'Nenhum arquivo encontrado',
  'No tracks given': 'Nenhuma música escolhida',
  'Archive expired or already downloaded': 'O ZIP venceu ou já foi baixado',
  'No embedded cover': 'Este arquivo não tem capa',
  'Too many items': 'Itens demais de uma vez',
  'Too many library folders': 'Pastas de biblioteca demais',
  'A folder sync is already running':
    'Já há uma sincronização de pastas em andamento',
  'Extra-folder sync is not ready':
    'O servidor ainda está iniciando. Tente de novo.',
  'The file is too large': 'O arquivo é grande demais',
  'File is too large': 'O arquivo é grande demais',
  'The file is empty': 'O arquivo está vazio',
  'A file is required': 'Escolha um arquivo',
  'External music operations are active. Wait for them to finish before enabling library-only mode.':
    'Há downloads ou buscas em andamento. Espere terminar antes de ligar o modo só biblioteca.',
  'Wait for external music operations to finish before enabling library-only mode.':
    'Há downloads ou buscas em andamento. Espere terminar antes de ligar o modo só biblioteca.',
  'Could not find title/artist columns in the CSV. Columns found: {columns}':
    'O CSV não tem colunas de título e artista. Colunas encontradas: {columns}',
  'No track/artist rows found in the CSV.':
    'O CSV não tem linhas com música e artista.',
  'CSV has more than {n} rows; split it into smaller files and import them separately.':
    'O CSV tem mais de {n} linhas; divida em arquivos menores e importe um de cada vez.',
  'Not a valid image': 'Esta imagem não é válida',
  'No image URL given': 'Informe o endereço da imagem',
  'Could not fetch that image': 'Não foi possível buscar essa imagem',
  'Sharpening artist pictures is already running':
    'As fotos dos artistas já estão sendo melhoradas',

  // ── Editing songs and replacing audio ──
  'Provide at least one metadata field': 'Marque pelo menos um campo',
  'Audio file is read-only': 'O arquivo de áudio é só leitura',
  'Unsupported audio format': 'Formato de áudio não aceito',
  'Unsupported format: {format}': 'Formato não aceito: {format}',
  'File changed while editing; reload and try again':
    'O arquivo mudou durante a edição; recarregue e tente de novo',
  'Track changed; reload and try again':
    'A música mudou; recarregue e tente de novo',
  'track_number must be an integer between 1 and 9999, or null':
    'O número da faixa precisa ser de 1 a 9999',
  'Could not edit metadata': 'Não foi possível editar as informações',
  'The tracks must all be from one album':
    'As músicas precisam ser do mesmo álbum',
  'The album is already a compilation': 'O álbum já é uma coletânea',
  'The album is not a compilation': 'O álbum não é uma coletânea',
  'No artist to give the album back':
    'Não há um artista para devolver ao álbum',
  'The rewritten file did not verify':
    'O arquivo regravado não passou na conferência',
  'Only {formats} files can be replaced':
    'Só dá para trocar arquivos {formats}',
  'Paste a link to one video or song': 'Cole o link de um vídeo ou música',
  'Could not read the tags': 'Não foi possível ler as informações do arquivo',
  'The file is no longer in the library':
    'O arquivo não está mais na biblioteca',
  'Upload an audio file: {formats}': 'Envie um arquivo de áudio: {formats}',
  'Could not read that SoundCloud track':
    'Não foi possível ler essa faixa do SoundCloud',
  'The download came out as {a}, not {b}':
    'O download veio em {a}, e não em {b}',
  'The downloaded audio could not be read':
    'Não foi possível ler o áudio baixado',
  'Could not convert the uploaded file':
    'Não foi possível converter o arquivo enviado',
  'The uploaded file is not readable audio':
    'O arquivo enviado não é um áudio válido',
  'The new audio could not be read': 'Não foi possível ler o áudio novo',
  'This track is already being replaced': 'Esta música já está sendo trocada',

  // ── Playlists ──
  'Playlist not found': 'Playlist não encontrada',
  'Only the owner can change this playlist':
    'Só o dono pode mudar esta playlist',
  'Only its owner can do that': 'Só o dono pode fazer isso',
  'Only an editor can change this playlist':
    'Só quem pode editar muda esta playlist',
  'Playlist {name} is imported and cannot be edited':
    'A playlist {name} foi importada e não pode ser editada',
  'Enter a playlist name': 'Dê um nome à playlist',
  'Empty playlist name': 'Dê um nome à playlist',
  'Enter a name of at most {n} characters':
    'Use um nome com até {n} caracteres',
  'That name is reserved for liked songs':
    'Esse nome é reservado para as músicas curtidas',
  'That playlist name is reserved': 'Esse nome de playlist é reservado',
  'A playlist named {name} already exists':
    'Já existe uma playlist chamada {name}',
  'A playlist with that name already exists':
    'Já existe uma playlist com esse nome',
  'The playlist changed meanwhile: reload it and try again':
    'A playlist mudou nesse meio-tempo: recarregue e tente de novo',
  'Playlist {name} can already be edited':
    'A playlist {name} já pode ser editada',
  'This playlist can already be edited': 'Esta playlist já pode ser editada',
  'Playlist {name} was not found': 'A playlist {name} não foi encontrada',
  'Playlists can hold at most {n} tracks':
    'Uma playlist pode ter no máximo {n} músicas',
  'Playlist ownership is temporarily unavailable':
    'A playlist está indisponível no momento. Tente de novo.',
  'Could not read {name}': 'Não foi possível ler {name}',
  'Could not write {name}': 'Não foi possível gravar {name}',
  'Could not remove {name}': 'Não foi possível remover {name}',
  'Hide at most {n} songs at a time': 'Oculte no máximo {n} músicas por vez',
  'Show at most {n} songs at a time': 'Mostre no máximo {n} músicas por vez',
  'Those songs are not in this playlist':
    'Essas músicas não estão nesta playlist',
  'A playlist must keep at least one song - delete it instead':
    'A playlist precisa ficar com pelo menos uma música. Se quiser, apague a playlist.',
  'Songs are removed from a Library playlist, not hidden':
    'Numa playlist da biblioteca, as músicas são removidas, não ocultadas',
  'Only a Library playlist can be deleted':
    'Só dá para apagar playlists criadas na biblioteca',
  'Only a Library playlist can be renamed':
    'Só dá para renomear playlists criadas na biblioteca',
  'Only a Library playlist can be edited':
    'Só dá para editar playlists criadas na biblioteca',
  'Only a Library playlist can change its cover':
    'Só dá para trocar a capa de playlists criadas na biblioteca',
  'Only playlists made in the Library can have editors':
    'Só playlists criadas na biblioteca podem ter editores',
  'Only public playlists can be followed':
    'Só dá para seguir playlists públicas',
  'Liked songs cannot be shared':
    'As músicas curtidas não podem ser compartilhadas',
  'Liked songs cannot be renamed':
    'As músicas curtidas não podem ser renomeadas',
  'Sharing playlists is turned off':
    'O compartilhamento de playlists está desligado',
  'This playlist has no owner to share it':
    'Esta playlist não tem dono para compartilhar',
  'Choose who to share the playlist with':
    'Escolha com quem compartilhar a playlist',
  'Editors must be among the people it is shared with':
    'Os editores precisam estar entre as pessoas com quem ela é compartilhada',
  'Nothing to hide or show': 'Nada para ocultar ou mostrar',
  'Playlist already complete': 'A playlist já está completa',
  'Missing playlist_url': 'Falta o link da playlist',
  'Invalid playlist source URL': 'Link de playlist inválido',
  'Not a Spotify, Deezer or YouTube Music playlist URL':
    'Este não é um link de playlist do Spotify, Deezer ou YouTube Music',
  'Only Spotify, Deezer and YouTube Music playlist and album links can be saved':
    'Só dá para salvar links de playlist e álbum do Spotify, Deezer e YouTube Music',
  'No tracks resolved to a file on disk': 'Nenhuma das músicas está baixada',
  'No accessible tracks found': 'Nenhuma música disponível encontrada',
  'Choose between 1 and 50 playlists': 'Escolha de 1 a 50 playlists',
  'Refresh the preview before importing': 'Atualize a prévia antes de importar',
  'Playlist could not be imported': 'Não foi possível importar a playlist',
  'Playlist exceeds the 2 MiB limit': 'A playlist passa do limite de 2 MB',
  'Playlist exceeds the entry limit': 'A playlist tem músicas demais',
  'M3U8 must be UTF-8': 'O arquivo M3U8 precisa estar em UTF-8',
  'Cover image is too large': 'A imagem da capa é grande demais',
  'Cover image must be between 1 byte and 10 MiB':
    'A imagem da capa pode ter até 10 MB',
  'Upload a valid JPEG, PNG or WebP image':
    'Envie uma imagem JPEG, PNG ou WebP válida',
  'Image conversion is unavailable':
    'A conversão de imagens não está disponível',
  'Could not decode cover image': 'Não foi possível ler a imagem da capa',
  'A cover check is already running':
    'Já há uma verificação de capas em andamento',

  // ── Watches (Monitor) ──
  'Monitor not ready': 'O monitor ainda está iniciando. Tente de novo.',
  'Monitor database not ready':
    'O monitor ainda está iniciando. Tente de novo.',
  'A Spotify, Deezer, YouTube Music or ListenBrainz playlist URL, or a Spotify, YouTube Music or MusicBrainz artist URL, is required':
    'Cole o link de uma playlist do Spotify, Deezer, YouTube Music ou ListenBrainz, ou de um artista do Spotify, YouTube Music ou MusicBrainz',
  'A Spotify, YouTube Music or Deezer artist URL is required':
    'Cole o link de um artista do Spotify, YouTube Music ou Deezer',
  "That is a Spotify user link (a listener's account), not an artist link. Use the artist page, open.spotify.com/artist/…, or search the artist by name.":
    'Esse link é de um usuário do Spotify, não de um artista. Use a página do artista (open.spotify.com/artist/…) ou busque pelo nome.',
  'Artist name required': 'Informe o nome do artista',
  'This artist is already being watched': 'Este artista já está monitorado',
  'This playlist is already being monitored':
    'Esta playlist já está monitorada',
  '"{name}" is already being watched': '“{name}” já está monitorado',
  'Choose at least one kind of release: album, single or ep':
    'Escolha pelo menos um tipo de lançamento: álbum, single ou EP',
  'This watch follows an artist; paste an artist URL':
    'Este monitoramento segue um artista; cole o link de um artista',
  'This watch follows a playlist; paste a playlist URL':
    'Este monitoramento segue uma playlist; cole o link de uma playlist',
  'Monitored playlist not found': 'Monitoramento não encontrado',
  'At most {n} watches at once': 'No máximo {n} monitoramentos por vez',
  'Only an artist watch has releases':
    'Só o monitoramento de artista tem lançamentos',
  'This artist is being checked right now':
    'Este artista está sendo verificado agora',
  'The watch lists no such release':
    'Esse lançamento não está no monitoramento',
  'No discography source answered':
    'Nenhuma fonte de discografia respondeu. Tente mais tarde.',
  'Downloaded file does not validate against the requested release':
    'O arquivo baixado não corresponde ao lançamento pedido',

  // ── Podcasts ──
  'Podcast store not ready':
    'Os podcasts ainda estão carregando. Tente de novo.',
  'Not a Spotify show or episode link':
    'Este não é um link de podcast do Spotify',
  'Could not read the show name from Spotify':
    'Não foi possível ler o nome do podcast no Spotify',
  'Already subscribed to this podcast': 'Você já segue este podcast',
  'Show not found': 'Podcast não encontrado',
  'Episode not found': 'Episódio não encontrado',
  'That link is not a podcast RSS feed':
    'Esse link não é de um feed de podcast',
  'Could not read a podcast feed from that link':
    'Não foi possível ler um podcast nesse link',
  '"{name}" has no public RSS feed — likely a Spotify-exclusive show, which Downtify cannot download':
    '“{name}” não tem feed público. Deve ser exclusivo do Spotify e não dá para baixar',
  'Download failed: {reason}': 'O download falhou: {reason}',

  // ── Settings and maintenance (admins) ──
  'Use a port from {a} to {b}': 'Use uma porta de {a} a {b}',
  'The port must be a number': 'A porta precisa ser um número',
  'Port {port} is already in use': 'A porta {port} já está em uso',
  'The port is set by {name}': 'A porta é definida por {name}',
  'The server name cannot be empty': 'O nome do servidor não pode ficar vazio',
  'slskd base URL is required when enabled':
    'Informe o endereço do slskd para ligar',
  'slskd API key is required when enabled':
    'Informe a chave do slskd para ligar',
  'Navidrome {label} is required when enabled':
    'Falta preencher um dado do Navidrome para ligar ({label})',
  'No songs matched in Navidrome library':
    'Nenhuma música encontrada na biblioteca do Navidrome',
  'Cookie storage is not ready yet':
    'O servidor ainda está iniciando. Tente de novo.',
  'Cookies are configured through the DOWNTIFY_COOKIES_FILE environment variable. Unset it to manage the file here.':
    'Os cookies estão configurados no servidor (DOWNTIFY_COOKIES_FILE). Tire essa configuração para cuidar do arquivo por aqui.',
  'Could not save the file: {reason}':
    'Não foi possível salvar o arquivo: {reason}',
  'Could not delete the file: {reason}':
    'Não foi possível apagar o arquivo: {reason}',
  'yt-dlp: YouTube no longer accepts these cookies':
    'O YouTube não aceita mais estes cookies',
  'No signed-in Google session in this cookies.txt':
    'Este cookies.txt não tem uma conta Google conectada',
  'YouTube answered HTTP {code} without its usual page':
    'O YouTube respondeu de forma inesperada (erro {code})',
  'YouTube could not be reached: {reason}':
    'Não foi possível acessar o YouTube',
  'YouTube signed this session out': 'O YouTube desconectou esta conta',
  'Not a Downtify backup file': 'Este não é um arquivo de backup do app',
  'This backup was made by a newer Downtify; update first':
    'Este backup é de uma versão mais nova; atualize o app antes',
  'A backup is running': 'Há um backup em andamento',
  'No backup file sent': 'Nenhum arquivo de backup enviado',
  'Backup file too large': 'O arquivo de backup é grande demais',
  'No such backup': 'Backup não encontrado',
  'Backup failed': 'O backup falhou',
  'Memory budget must be a number':
    'O orçamento de memória precisa ser um número',
  'Memory budget must be between 0 and 1024 GB':
    'O orçamento de memória precisa ser de 0 a 1024 GB',
  'Could not save Focus mode': 'Não foi possível salvar o modo foco',
  'It was taken off the maintenance line.': 'Foi tirado da fila de manutenção.',
  'A library upgrade is already running':
    'Já há uma melhoria da biblioteca em andamento',
  'An upgrade of YouTube downloads is already running':
    'Já há uma melhoria dos downloads do YouTube em andamento',
  'Library upgrade not ready':
    'O servidor ainda está iniciando. Tente de novo.',
  'Scan the library before upgrading it':
    'Verifique a biblioteca antes de melhorar',
  'Resume the global queue before upgrading':
    'Retome a fila de downloads antes de melhorar',
  'Nothing to resume': 'Nada para retomar',
  'Fill in the channel first': 'Preencha o canal antes',
  '{channel} is rate limiting':
    '{channel} recebeu avisos demais. Tente depois.',
  '{channel} answered HTTP {code}': '{channel} respondeu com erro {code}',
  'Could not reach {channel} ({reason})': 'Não foi possível acessar {channel}',
  'The companion never answered': 'O companheiro não respondeu',
  'This setup link has expired: make a new one in Downtify':
    'Este link de configuração venceu: crie outro no app',
  'Downtify cannot restart itself here':
    'O app não consegue reiniciar sozinho neste servidor',
  'Not ready yet': 'Ainda não está pronto. Tente de novo.',
  'Not finished yet': 'Ainda não terminou',

  // ── Requests the page got wrong ──
  'Invalid request': 'Pedido inválido',
  'Invalid payload': 'Pedido inválido',
  'Invalid JSON': 'Pedido inválido',
  'Expected a JSON object': 'Pedido inválido',
  'Unknown action': 'Ação desconhecida',
}
