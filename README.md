 <div align="center">

# 🔴 J.A.R.V.I.S. — NEURAL HUD

### Assistente pessoal experimental com inteligência artificial, voz, automação e interface holográfica.

![Python](https://img.shields.io/badge/Python-3.13-3776AB?style=for-the-badge&logo=python&logoColor=white)
![Windows](https://img.shields.io/badge/Windows-10%20%2F%2011-0078D4?style=for-the-badge&logo=windows&logoColor=white)
![Status](https://img.shields.io/badge/Status-Em%20desenvolvimento-orange?style=for-the-badge)
![Interface](https://img.shields.io/badge/Interface-Pygame%20%2B%20OpenGL-00B8D9?style=for-the-badge)

**Uma central de inteligência pessoal em construção.**

</div>

---

## ◈ Sobre o projeto

O **J.A.R.V.I.S. — Neural HUD** é um assistente pessoal experimental desenvolvido em Python, inspirado nas interfaces de inteligência artificial da ficção científica.

O projeto combina inteligência artificial, reconhecimento de voz, síntese de fala, automação do Windows e uma interface gráfica futurista.

O objetivo é construir um assistente capaz de interagir com o usuário por voz e texto, executar tarefas e apresentar informações por meio de um HUD animado.

## ⚡ Funcionalidades

| Sistema | Descrição |
|---|---|
| 🔵 Neural HUD | Olho animado, partículas, scanlines, iluminação e efeitos OpenGL. |
| 💬 Chat | Conversas por texto, histórico, pesquisa e rolagem. |
| 🎙️ Reconhecimento de voz | Entrada de comandos falados utilizando Whisper. |
| 🔊 Síntese de voz | Respostas faladas utilizando Piper TTS. |
| 🧠 Inteligência artificial | Integração com modelos da Groq e alternativa local via Ollama. |
| 🔴 Corrupção progressiva | Transição visual de azul/ciano para vermelho, com glitches e alterações de personalidade textual. |
| ⚙️ Automação | Abertura de aplicativos e controle de funções do Windows. |
| 🌦️ Clima | Consulta de condições meteorológicas. |
| ⏰ Lembretes | Notificações locais com alertas sonoros. |
| 📱 WhatsApp | Preparação de mensagens com confirmação antes do envio. |
| 🖐️ Controle por gestos | Reconhecimento de gestos utilizando MediaPipe e OpenCV. |
| 🎨 Geração de imagens | Integração com serviço externo de geração de imagens. |
| 🧊 Modelos 3D | Solicitação de geração de modelos no formato GLB por serviço externo. |
| 📋 Área de transferência | Leitura de textos copiados e digitação automatizada. |
| 💻 Monitoramento | Consulta de informações básicas do computador. |

> ⚠️ O projeto está em desenvolvimento. Algumas funcionalidades dependem de APIs externas, modelos locais, credenciais e configurações adicionais. A disponibilidade pode variar conforme o computador e o ambiente.

## 🖥️ Interface

O HUD utiliza uma identidade visual futurista com elementos inspirados em sistemas de inteligência artificial:

- Olho central animado.
- Painéis holográficos.
- Iluminação azul e ciano.
- Efeitos de partículas.
- Scanlines e distorções digitais.
- Sistema visual de corrupção progressiva.
- Interface de comunicação J.A.R.V.I.S.

## 🔴 Sistema de corrupção

O Jarvis possui um sistema de corrupção visual progressiva que modifica a aparência do HUD conforme o nível de corrupção aumenta.

| Nível | Estado visual |
|---|---|
| 0% | Interface azul e estável. |
| 25% | Primeiras interferências e detalhes vermelhos. |
| 50% | Corrupção intermediária e glitches mais visíveis. |
| 75% | Interface intensamente alterada. |
| 100% | Visual predominantemente vermelho e escuro. |

A corrupção também influencia o estilo narrativo das respostas do Jarvis, sem alterar suas capacidades reais.

## 🛠️ Tecnologias utilizadas

- Python
- Pygame
- PyOpenGL
- NumPy
- Groq API
- OpenAI SDK
- Piper TTS
- Whisper
- MediaPipe
- OpenCV
- PyAutoGUI
- Requests
- PyWhatKit
- SoundDevice
- PyAudio
- yt-dlp

## 📋 Requisitos

- Windows 10 ou Windows 11.
- Python 3.13, versão utilizada no ambiente de desenvolvimento.
- GPU ou driver compatível com OpenGL 3.3 para o HUD acelerado.
- Microfone para interação por voz.
- Webcam para controle por gestos.
- Conexão com a internet para serviços externos.
- Ollama instalado, caso queira utilizar um modelo local.

## 🚀 Instalação

### 1. Clonar o repositório

```bash
git clone <URL_DO_REPOSITORIO>
cd <PASTA_DO_REPOSITORIO>
```

### 2. Criar ambiente virtual

```bash
python -m venv .venv
```

### 3. Ativar ambiente virtual

```bash
.venv\Scripts\activate
```

### 4. Atualizar o pip

```bash
python -m pip install --upgrade pip setuptools wheel
```

### 5. Instalar dependências

```bash
python -m pip install -r requirements.txt
```

> Algumas bibliotecas de áudio, vídeo e visão computacional podem exigir componentes adicionais ou versões compatíveis do Python.

## 🔑 Configuração

O projeto utiliza arquivos locais de configuração e credenciais.

| Arquivo | Finalidade |
|---|---|
| `Config.py` | Configuração das chaves e parâmetros utilizados pelo projeto. |
| `login.py` | Módulo local de autenticação/configuração. |
| `pt-BR-razo-medium.onnx` | Modelo de voz Piper. |
| `pt_BR-razo-medium.onnx.json` | Configuração do modelo de voz. |
| `hand_landmarker.task` | Modelo utilizado pelo controle por gestos. |

Esses arquivos devem ser preparados localmente e corresponder aos imports e caminhos utilizados no código.

**Nunca publique chaves de API, senhas, tokens ou credenciais pessoais no GitHub.**

## ▶️ Executar o Jarvis

Com as dependências e os arquivos locais configurados:

```bash
python Jarvis_Neural_HUD_chat_redesign.py
```

Caso o arquivo principal tenha outro nome no seu projeto, substitua pelo nome correto.

## ⌨️ Atalhos do HUD

| Tecla | Função |
|---|---|
| `F1` | Iniciar interação por voz. |
| `F2` | Abrir entrada de texto. |
| `F3` | Abrir ou fechar o chat completo. |
| `F4` | Modo Observação. |
| `F5` | Modo Diagnóstico. |
| `F6` | Modo Corrupção Intensa. |
| `Espaço` | Pausar ou retomar a corrupção. |
| `R` | Reiniciar a corrupção. |
| `G` | Alternar efeito glow. |
| `F11` | Alternar tela cheia. |
| `0` | Limpar estado forçado, quando aplicável. |
| `Esc` | Cancelar entrada ou sair, conforme o contexto. |

Dentro do chat F3, os atalhos de corrupção utilizam `Ctrl + Espaço` e `Ctrl + R` para evitar interferência na digitação.

## 📁 Estrutura do projeto

Exemplo de organização:

```text
Projeto_Jarvis/
│
├── code_sem_paineis_laterais.py
├── Config.py
├── login.py
├── requirements.txt
├── README.md
├── .gitignore
│
├── pt-BR-razo-medium.onnx
├── pt_BR-razo-medium.onnx.json
├── hand_landmarker.task
│
├── memoria.json
├── conversas_chat.json
│
├── Downloads_Jarvis/
├── Imagens_Jarvis/
├── Modelos_3D/
│
└── .venv/
```

A estrutura pode variar conforme a versão e os recursos utilizados.

## 🧠 Modelo local

O Jarvis possui suporte a uma alternativa local utilizando Ollama.

Para utilizar esse recurso:

1. Instale o Ollama.
2. Baixe um modelo compatível.
3. Confira o nome configurado em `MODELO_LOCAL`.
4. Inicie o serviço local do Ollama.

A utilização do modelo local depende da disponibilidade dos recursos do computador.

## 🔐 Segurança

O Jarvis pode executar ações no computador. Por isso, algumas precauções são importantes:

- Não publique arquivos que contenham chaves de API.
- Não compartilhe credenciais ou tokens.
- Revise ações automatizadas antes de executá-las.
- Confira destinatário e mensagem antes de confirmar um envio pelo WhatsApp.
- Respeite a privacidade ao utilizar webcam e reconhecimento de gestos.
- Tenha cuidado com comandos de desligamento, reinicialização e encerramento de processos.
- Mantenha arquivos pessoais e históricos fora do repositório público.

## 🚧 Funcionalidades futuras

Algumas ideias planejadas para as próximas versões:

- Integração com Google Agenda.
- Sistema de automações personalizadas.
- Modo Desktop Presence, com HUD sem moldura e posicionamento livre.
- Melhorias no Sentinel.
- Integrações com dispositivos domésticos.
- Novos módulos de inteligência contextual.

**Esses recursos ainda não devem ser considerados disponíveis nesta versão.**

## 🤝 Contribuições

Ideias, sugestões e relatos de bugs são bem-vindos!

Para contribuir:

1. Descreva a melhoria ou o problema.
2. Informe como reproduzir o erro.
3. Não envie credenciais ou dados pessoais.
4. Teste suas alterações antes de enviar uma contribuição.

## 📌 Status do projeto

**J.A.R.V.I.S. — NEURAL HUD**

Projeto pessoal experimental, desenvolvido com foco em programação Python, inteligência artificial, automação e interfaces futuristas.

---

<div align="center">

### 🔴 J.A.R.V.I.S. // NEURAL SYSTEM

**BUILDING THE FUTURE, ONE MODULE AT A TIME.**

*Desenvolvido com Python.*

</div>
