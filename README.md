<div align="center">J.A.R.V.I.S. — NEURAL HUD
Assistente pessoal experimental com voz, inteligência artificial e interface holográfica para Windows.




Uma central de inteligência pessoal em construção.
Um projeto para explorar Python, automação, interação por voz e interfaces inspiradas em HUDs de ficção científica.

</div>✦ Sobre o projeto
O J.A.R.V.I.S. — Neural HUD é um assistente pessoal experimental desenvolvido em Python. Ele combina uma interface gráfica futurista com recursos de conversa por texto e voz, ferramentas de automação e integrações com serviços externos.

A proposta é reunir tudo em uma única experiência: um HUD animado, um chat com histórico, uma personalidade que acompanha o estado visual do sistema e ferramentas para ajudar em tarefas do dia a dia no Windows.
⚠️ Projeto em desenvolvimento: os recursos dependem das bibliotecas, modelos locais, credenciais e serviços configurados. O funcionamento pode variar entre computadores. Nem todas as integrações foram validadas em todos os ambientes.

✧ Destaques
Módulo	O que oferece
Neural HUD	Olho animado, partículas, iluminação, scanlines, efeitos de glitch e renderização com Pygame/OpenGL.
Chat	Conversa por texto, histórico de conversas, pesquisa e rolagem.
Voz	Entrada por voz e respostas faladas usando os componentes configurados no projeto.
IA	Integração com modelos da Groq e opção de modelo local via Ollama, quando configurados.
Corrupção visual	Evolução visual de azul/ciano para vermelho, com efeitos progressivos e mudanças no estilo textual.
Automação	Ferramentas para abrir programas e controlar algumas funções do Windows.


⚙️ Recursos no código
- Conversar com modelos disponibilizados pela Groq.
- Usar um modelo local por meio do Ollama como alternativa, quando instalado e configurado.
- Reconhecer fala usando Whisper pela API da Groq.
- Gerar respostas faladas usando Piper TTS e um modelo de voz local.
- Consultar o clima de uma cidade.
- Criar lembretes locais com aviso sonoro e janela de notificação.
- Preparar mensagens para WhatsApp; o envio depende de confirmação posterior.
- Abrir aplicativos pela pesquisa do Windows.
- Controlar algumas funções do Windows, como volume, brilho (quando suportado), janelas e reprodução de mídia.
- Consultar informações básicas do computador.
- Ler a área de transferência e digitar texto no aplicativo em foco.
- Baixar vídeos com yt-dlp, quando solicitado e permitido.
- Solicitar geração de imagens e salvar os arquivos localmente.
- Controlar ações por gestos da mão usando MediaPipe, webcam e OpenCV.
- Solicitar geração de modelos 3D em GLB por um serviço externo; esse recurso depende da autenticação e disponibilidade da API.
A presença de uma função no código não garante que ela esteja pronta para qualquer computador ou conta. Algumas ferramentas exigem configuração adicional e podem precisar de ajustes.
🖥️ Requisitos
- Windows 10 ou Windows 11.
- Python 3.13 é a versão usada no ambiente de desenvolvimento atual. Outras versões podem exigir ajustes nas dependências.
- Driver/GPU compatível com OpenGL 3.3 para o HUD acelerado.
- Microfone para usar a entrada por voz.
- Webcam e o arquivo de modelo do MediaPipe para controle por gestos.
- Internet para recursos que usam APIs externas.
- Ollama instalado e com um modelo local configurado, caso queira usar a alternativa local.
🚀 Instalação
1. Baixe o projeto
git clone <URL_DO_REPOSITORIO>
cd <PASTA_DO_REPOSITORIO>
2. Crie um ambiente virtual
python -m venv .venv
.venv\Scripts\activate
3. Atualize o instalador e instale as dependências
python -m pip install --upgrade pip setuptools wheel
python -m pip install -r requirements.txt
💡 Algumas dependências de áudio, vídeo e visão computacional podem exigir componentes adicionais do Windows ou versões compatíveis do Python. Se algum pacote falhar, confira a documentação dele antes de alterar as versões do ambiente.

🔑 Configuração local
O projeto importa módulos locais que contêm configurações e credenciais. Eles precisam existir na pasta do projeto, mas não devem ser publicados no GitHub.
Arquivo	Finalidade
Config.py	Deve fornecer as variáveis chavegroq e chavepoli utilizadas pelo projeto.
login.py	Módulo local importado pelo programa; mantenha a versão correspondente à sua configuração.
pt-BR-razo-medium.onnx	Modelo de voz Piper.
pt_BR-razo-medium.onnx.json	Configuração do modelo de voz Piper.
hand_landmarker.task	Modelo necessário para ativar o controle por gestos.


O nome e a localização dos arquivos devem corresponder ao que o código espera. Consulte as mensagens do terminal caso algum recurso informe que está faltando um modelo ou configuração.
Proteja seus dados
Não publique chaves de API, tokens, arquivos de autenticação, históricos de conversa ou dados pessoais. O .gitignore ajuda a excluir arquivos locais, mas sempre revise o que será enviado antes de fazer git push.
▶️ Como executar
Com as dependências e os arquivos locais preparados, execute o arquivo principal:
python Jarvis_Neural_HUD_chat_redesign.py
Se o arquivo principal tiver outro nome no seu clone, use o nome real do arquivo Python que contém a função main().
⌨️ Atalhos do HUD
Tecla	Ação
F1	Iniciar interação por voz
F2	Abrir a entrada de texto no HUD principal
F3	Abrir/fechar a interface completa de chat
F4	Modo Observação
F5	Modo Diagnóstico
F6	Modo de Corrupção Intensa
Espaço	Pausar/retomar a progressão da corrupção
R	Reiniciar a corrupção
G	Alternar o efeito de glow
F11	Alternar tela cheia
0	Limpar estado forçado, quando aplicável
Esc	Cancelar a entrada de texto ou sair, conforme o contexto


Dentro do chat F3, os atalhos de corrupção usam Ctrl + Espaço e Ctrl + R para não interferir na digitação.
📁 Arquivos gerados durante o uso
O Jarvis pode criar arquivos e pastas locais, por exemplo:
Projeto_Jarvis/
├── memoria.json          # Histórico principal da conversa
├── conversas_chat.json   # Conversas salvas pelo chat
├── input.wav             # Áudio temporário da entrada por voz
├── Downloads_Jarvis/     # Downloads solicitados
├── Imagens_Jarvis/       # Imagens geradas
└── Modelos_3D/           # Modelos GLB gerados, quando disponíveis
Esses dados podem conter informações pessoais. Mantenha-os privados e faça backups apenas em locais confiáveis.
🧭 O que ainda não está integrado
Google Agenda ainda não faz parte desta versão. Atualmente, o Jarvis não consulta, cria, edita ou exclui eventos do Google Calendar.

Outras ideias em planejamento também não devem ser consideradas recursos disponíveis até serem implementadas e testadas no projeto.
🛡️ Segurança e uso responsável
O Jarvis pode executar ações no computador, como digitar texto, fechar processos, alterar volume, controlar janelas e solicitar desligamento ou reinicialização. Confira o que está sendo solicitado antes de autorizar uma ação e teste primeiro em um ambiente seguro.
- Não coloque chaves de API ou tokens diretamente em arquivos públicos.
- Não compartilhe Config.py, login.py, credentials.json, credenciais.json ou token.json.
- Antes de confirmar um envio pelo WhatsApp, confira o destinatário e o conteúdo da mensagem.
- Use câmera e reconhecimento de gestos respeitando a privacidade das pessoas envolvidas.
- Respeite direitos autorais, permissões e termos dos serviços ao gerar ou baixar conteúdo.
- Peça ajuda de um responsável ao configurar contas, credenciais ou funções que possam afetar o computador.
🧰 Tecnologias
Python · Pygame · PyOpenGL · NumPy · Groq · OpenAI SDK · Piper TTS · Whisper · MediaPipe · OpenCV · PyAutoGUI · Requests · yt-dlp
🤝 Contribuições
Sugestões, relatos de bugs e melhorias são bem-vindos!
1. Descreva o problema ou a melhoria com o máximo de clareza possível.
2. Não envie credenciais, tokens, históricos pessoais ou arquivos grandes de modelos.
3. Teste as alterações antes de abrir uma contribuição e informe o que realmente foi testado.
<div align="center">J.A.R.V.I.S. — NEURAL HUD
Um projeto pessoal de programação, automação e interfaces futuristas.
</div>
