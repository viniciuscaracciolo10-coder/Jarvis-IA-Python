J.A.R.V.I.S. — Neural HUD
Assistente pessoal experimental desenvolvido em Python, com interface futurista inspirada em HUDs de ficção científica. O projeto reúne uma interface gráfica em Pygame/OpenGL, interação por voz e texto e ferramentas para automatizar algumas tarefas no Windows.
Status: projeto em desenvolvimento. Algumas funções dependem de modelos locais, chaves de API, serviços externos ou configurações específicas do Windows. Nem todos os recursos foram validados em todos os computadores.

Visão geral
O Jarvis foi pensado como um assistente modular: a interface visual, a conversa com a IA, a voz e as ferramentas do computador trabalham em conjunto.
Interface e interação
- HUD renderizado com Pygame e OpenGL 3.3.
- Olho animado, partículas, efeitos de iluminação, varredura e glitch.
- Transição visual entre tons azuis/ciano e vermelhos conforme o nível de corrupção.
- Chat de texto com histórico de conversas, pesquisa e rolagem.
- Entrada por voz e por texto.
- Personalidade textual que muda de acordo com o nível de corrupção do HUD.
Recursos disponíveis no código
- Conversar com modelos da Groq e usar um modelo local via Ollama como alternativa, quando configurado.
- Reconhecimento de voz usando Whisper pela API da Groq.
- Resposta falada usando Piper TTS, com o modelo de voz local configurado.
- Consultar o clima de uma cidade.
- Criar lembretes locais com aviso sonoro e janela de notificação.
- Preparar mensagens para WhatsApp; o envio exige uma confirmação posterior.
- Abrir programas pela pesquisa do Windows.
- Controlar algumas funções do Windows, como volume, brilho (quando suportado), janelas e reprodução de mídia.
- Consultar informações básicas do computador.
- Ler a área de transferência e digitar texto no aplicativo em foco.
- Baixar vídeos usando yt-dlp, quando permitido e solicitado.
- Solicitar geração de imagens e salvar os arquivos localmente.
- Controle por gestos da mão usando MediaPipe, webcam e OpenCV.
- Solicitar geração de modelos 3D em GLB por um serviço externo; essa integração depende da autenticação e disponibilidade da API e pode exigir ajustes.
A disponibilidade de cada ferramenta depende das bibliotecas instaladas, das credenciais configuradas e dos serviços externos utilizados.
Requisitos
- Windows 10 ou Windows 11.
- Python 3.13 é a versão usada no ambiente de desenvolvimento atual; outras versões podem exigir ajustes de dependências.
- GPU/driver compatível com OpenGL 3.3 para o HUD acelerado por OpenGL.
- Microfone para entrada por voz.
- Webcam e o arquivo do modelo MediaPipe para usar controle por gestos.
- Conexão com a internet para recursos que usam APIs externas.
- Ollama instalado e com o modelo local configurado, caso queira usar o modo de contingência local.
Instalação
Clone o repositório e entre na pasta do projeto:
git clone <URL_DO_REPOSITORIO>
cd <PASTA_DO_REPOSITORIO>
Crie e ative um ambiente virtual (recomendado):
python -m venv .venv
.venv\Scripts\activate
Atualize o pip e instale as dependências:
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
Algumas dependências de áudio, vídeo e visão computacional podem precisar de componentes adicionais do Windows ou de uma versão compatível do Python. Se a instalação de um pacote falhar, consulte a documentação desse pacote antes de alterar as versões do ambiente.
Arquivos locais necessários
O código importa módulos locais que contêm configurações e credenciais. Eles não devem ser publicados no GitHub:
- Config.py — deve fornecer as variáveis chavegroq e chavepoli usadas pelo projeto.
- login.py — módulo local importado pelo programa; mantenha a versão correspondente à sua configuração.
A voz Piper é carregada a partir destes arquivos na pasta do projeto:
- pt-BR-razo-medium.onnx
- pt_BR-razo-medium.onnx.json
Para ativar o controle por gestos, o código espera o modelo hand_landmarker.task na pasta do projeto.

Não publique chaves de API, arquivos de autenticação, tokens, histórico de conversas ou dados pessoais. O .gitignore do projeto já exclui alguns desses arquivos locais; confira sempre a lista de arquivos antes de fazer git push.
Executar
Com as dependências e os arquivos locais preparados, execute o arquivo principal:
python Jarvis_Neural_HUD_chat_redesign.py
Se o arquivo principal tiver outro nome no seu clone, use o nome real do arquivo Python que contém a função main().
Atalhos principais
Tecla	Ação
F1	Iniciar interação por voz
F2	Abrir entrada de texto no HUD principal
F3	Abrir/fechar a interface completa de chat
F4	Modo Observação
F5	Modo Diagnóstico
F6	Modo de Corrupção Intensa
Espaço	Pausar/retomar a progressão da corrupção
R	Reiniciar a corrupção
G	Alternar o efeito de glow
F11	Alternar tela cheia
0	Limpar estado forçado, quando aplicável
Esc	Cancelar a entrada de texto ou sair do programa, conforme o contexto


Dentro do chat F3, os atalhos de corrupção usam Ctrl + Espaço e Ctrl + R para não interferir na digitação.
Dados criados durante o uso
O Jarvis pode criar arquivos e pastas locais, por exemplo:
- memoria.json — histórico principal da conversa.
- conversas_chat.json — conversas salvas pela interface de chat.
- Downloads_Jarvis/ — downloads solicitados.
- Imagens_Jarvis/ — imagens geradas.
- Modelos_3D/ — modelos GLB gerados, quando a API externa estiver funcionando.
- input.wav — gravação temporária usada na entrada por voz.
Esses dados podem conter informações pessoais. Mantenha-os privados e faça backup apenas em locais confiáveis.
Integrações que ainda não fazem parte do Jarvis
Google Agenda ainda não está integrado. O Jarvis não consulta, cria, edita ou exclui eventos do Google Calendar nesta versão. Uma integração futura deve ser configurada separadamente, com autorização OAuth e permissões explícitas.

Outras ideias em planejamento não devem ser consideradas funções disponíveis até serem implementadas e testadas no projeto.
Segurança e uso responsável
O Jarvis pode executar ações no computador, como digitar texto, fechar processos, alterar volume, controlar janelas e solicitar desligamento ou reinicialização. Revise o que está sendo solicitado antes de autorizar ações e teste primeiro em um ambiente seguro.
- Não coloque chaves de API ou tokens diretamente em arquivos públicos.
- Não compartilhe Config.py, login.py, credentials.json, credenciais.json ou token.json.
- Use o recurso de preparação de WhatsApp e confira destinatário e mensagem antes de confirmar o envio.
- Use câmera e reconhecimento de gestos apenas com conhecimento das pessoas envolvidas e respeitando a privacidade.
- A geração e o download de conteúdo devem respeitar direitos autorais, permissões e os termos dos serviços utilizados.
- Peça ajuda de um responsável ao configurar contas, credenciais ou funções que possam afetar o computador.
Tecnologias utilizadas
Python · Pygame · PyOpenGL · NumPy · Groq · OpenAI SDK · Piper TTS · Whisper · MediaPipe · OpenCV · PyAutoGUI · Requests · yt-dlp
Contribuições
Sugestões, relatos de bugs e melhorias são bem-vindos. Ao contribuir:
1. Descreva o problema ou a melhoria.
2. Evite enviar credenciais, tokens, históricos pessoais ou arquivos grandes de modelos.
3. Teste as alterações antes de abrir uma contribuição e informe o que foi realmente testado.
Desenvolvido como um projeto pessoal e experimental de programação, automação e interfaces futuristas.
