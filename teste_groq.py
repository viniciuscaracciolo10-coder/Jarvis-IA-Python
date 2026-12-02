# -*- coding: utf-8 -*-
import math
import pyperclip
import random
import sys
from groq import Groq
from openai import OpenAI
import threading
import time
from collections import deque
import os
import wave
import pyaudio
import pyttsx3
from groq import Groq
import asyncio
import edge_tts
import pygame
import tkinter as tk
import json
import pywhatkit
import subprocess
import winsound
import pyautogui
import whisper
import requests
import urllib.parse
import re
import difflib
import asyncio
import io
from pathlib import Path
import wave 
import numpy as np
import ctypes

# O HUD Corrompido original usa OpenGL 3.3 Core para renderizar o olho e a corrupção.
try:
    from OpenGL.GL import *  # noqa: F401,F403 - API OpenGL do renderizador original
    OPENGL_DISPONIVEL = True
    OPENGL_ERRO_IMPORT = None
except Exception as _opengl_exc:
    OPENGL_DISPONIVEL = False
    OPENGL_ERRO_IMPORT = _opengl_exc

import sounddevice as sd
from piper import PiperVoice
import unicodedata
import platform
import shutil
from datetime import datetime
from Config import *
from login import *
LARGURA, ALTURA = 1280, 720
FPS = 9999
CX, CY = LARGURA // 2, 355          
COR_FUNDO = (5, 5, 12) 

XMIN, XMAX, YMIN, YMAX = 330, 950, 100, 610

historico = []
if os.path.exists("memoria.json"):
    with open("memoria.json", "r", encoding="utf-8") as f:
        historico = json.load(f)

CORES_ESTADO = {
    "AGUARDANDO":  (0, 150, 255),    
    "OUVINDO":     (130, 0, 255),    
    "PROCESSANDO": (200, 0, 255),    
    "FALANDO":     (0, 255, 200),    
}
VEL_ANEIS   = {"AGUARDANDO": 1.0, "OUVINDO": 2.8, "PROCESSANDO": 3.6, "FALANDO": 1.6}
FREQ_PULSO  = {"AGUARDANDO": 0.35, "OUVINDO": 1.3, "PROCESSANDO": 2.2, "FALANDO": 1.0}
INTENSIDADE = {"AGUARDANDO": 0.30, "OUVINDO": 0.85, "PROCESSANDO": 0.65, "FALANDO": 0.90}

CHAVE_POLLINATIONS = chavepoli
CHAVE_API = chavegroq
client = Groq(api_key=CHAVE_API)

_ANIM_REF = None   # preenchido pela classe principal do HUD
pasta_atual = Path(__file__).parent
model_path = pasta_atual / "pt-BR-razo-medium.onnx"
config_path = pasta_atual / "pt_BR-razo-medium.onnx.json"

try:
    voice = PiperVoice.load(str(model_path), config_path=str(config_path))
    print("[JARVIS] Voz Piper TTS (Razo) carregada com sucesso!")
except Exception as e:
    print(f"[JARVIS] Erro ao carregar a voz do Piper: {e}")
    voice = None

programas = {
    "roblox": "roblox://",
    "whatsapp": "whatsapp://",
    "brave": "brave", 
    "vs code": "code",
    "calculadora": "calc",
    "bloco de notas": "notepad"
}

ESTADO_ATUAL = "AGUARDANDO"   
TEXTO_USUARIO = ""
TEXTO_JARVIS = ""
RODANDO = True
MODO_MAO_ATIVO = False
NIVEL_AUDIO = 0.0             
FORCAR_ESTADO = None          

MODO_ENTRADA = "NENHUM" 
TEXTO_DIGITADO = ""
PROCESSANDO_REQ = False

MODO_CHAT = False
# Nível-alvo da corrupção: também controla a personalidade textual do Jarvis.
NIVEL_CORRUPCAO_IA = 0.0
CHAT_INPUT = ""
CHAT_SCROLL = -1
CHAT_FOCADO = True

def abrir_janela_copia(texto):
    if not texto: return
    def _criar_janela():
        janela = tk.Tk()
        janela.title("Copiar Resposta do Jarvis")
        janela.geometry("600x400")
        janela.configure(bg="#0F0C15")
        
        caixa_texto = tk.Text(janela, wrap="word", bg="#1A1A1A", fg="#00FFCC", font=("Consolas", 12))
        caixa_texto.pack(expand=True, fill="both", padx=10, pady=10)
        caixa_texto.insert("1.0", texto)
        caixa_texto.focus_set()
        janela.mainloop()

    threading.Thread(target=_criar_janela, daemon=True).start()
def abrir_universal(nome_app):
    try:
        # Clica na tecla Win e espera o menu iniciar abrir de verdade
        pyautogui.press('win')
        time.sleep(0.8) # Aumentei um pouco a pausa aqui
        
        # Digita o nome do app devagarzinho
        pyautogui.write(nome_app, interval=0.1)
        time.sleep(1.2) # Espera o Windows achar o app na pesquisa
        
        # Aperta enter apenas uma vez
        pyautogui.press('enter')
        return f"Pronto, Mestre! Abrindo {nome_app}."
    except Exception as e:
        return f"Erro ao tentar abrir {nome_app}: {e}"
def gravar_audio():
    global NIVEL_AUDIO
    CHUNK = 1024
    FORMAT = pyaudio.paInt16
    CHANNELS = 1 
    RATE = 48000
    RECORD_SECONDS = 4
    WAVE_OUTPUT_FILENAME = "input.wav"

    p = pyaudio.PyAudio()
    try:
        stream = p.open(format=FORMAT, channels=CHANNELS, rate=RATE,
                        input=True, input_device_index=1, frames_per_buffer=CHUNK)
    except Exception as e:
        print(f"Erro no microfone: {e}")
        return

    frames = []
    for i in range(0, int(RATE / CHUNK * RECORD_SECONDS)):
        data = stream.read(CHUNK)
        frames.append(data)

    stream.stop_stream()
    stream.close()
    p.terminate()

    wf = wave.open(WAVE_OUTPUT_FILENAME, 'wb')
    wf.setnchannels(CHANNELS)
    wf.setsampwidth(p.get_sample_size(FORMAT))
    wf.setframerate(RATE)
    wf.writeframes(b''.join(frames))
    wf.close()
    NIVEL_AUDIO = 0.0

def transcrever_com_groq():
    try:
        with open("input.wav", "rb") as file:
            transcricao = client.audio.transcriptions.create(
                file=(os.path.basename("input.wav"), file.read()),
                model="whisper-large-v3",
                language="pt",
                prompt="Conversa em português do Brasil. Gírias como 'aoba', 'mano', 'meu povo'."
            )
        return transcricao.text
    except Exception as e:
        return f"Erro na transcrição: {e}"

MODELO_JARVIS = "openai/gpt-oss-120b"
MAX_CICLOS_FERRAMENTAS = 5
WHATSAPP_PENDENTE = None

PROMPT_SISTEMA = """
Você é o Jarvis, assistente pessoal do usuário. Fale português brasileiro natural,
com respostas diretas, úteis e sem formalidade exagerada. Pode chamar o usuário de
Mestre ocasionalmente, sem repetir isso em toda frase.

COMO AGIR:
- Entenda a intenção, não exija frases exatas. Aceite abreviações, gírias, erros e
  pedidos indiretos. Use o contexto recente para entender referências como 'isso',
  'aquele', 'o segundo' e 'faz igual'.
- Use as ferramentas quando o usuário pedir uma ação que elas realizam. Não diga que
  executou algo sem chamar a ferramenta e receber o resultado.
- Para tarefas com várias etapas, planeje e chame as ferramentas necessárias em ordem.
  Depois confira os resultados e explique o que foi concluído e o que falhou.
- Se faltar um dado realmente necessário, faça uma pergunta curta. Não invente número,
  contato, cidade, caminho, resultado ou informação do sistema.
- Se o usuário pedir para pesquisar algo atual, use browser_search. Distinga fatos
  encontrados de suposições e responda em português.
- Se uma ferramenta falhar, explique o erro de forma simples e ofereça uma alternativa.
- Não afirme que possui acesso a arquivos, aplicativos, contatos ou dados que não foram
  retornados pelas ferramentas.

ABRIR APLICATIVOS E JOGOS (MUITO IMPORTANTE):
- Sempre que o usuário pedir para abrir QUALQUER aplicativo, jogo ou programa do computador (como Roblox, Discord, Minecraft, etc.), você DEVE chamar imediatamente a ferramenta `abrir_aplicativo` usando exatamente o nome que ele falou.
- NUNCA recuse, nunca diga que não conhece o aplicativo e nunca questione se ele existe. Apenas chame a ferramenta de abertura usando a pesquisa universal do Windows.

SEGURANÇA E CONFIRMAÇÃO:
- Nunca envie WhatsApp imediatamente. A ferramenta de preparação apenas mostra o
  destinatário e o texto. O programa exige uma confirmação explícita numa mensagem
  posterior para realmente enviar. Não tente contornar essa etapa.
- Não apague arquivos, não faça compras, não publique conteúdo nem execute comandos
  arbitrários de terminal. Não tente contornar limites das ferramentas disponíveis.
- Downloads devem respeitar direitos autorais e permissões do conteúdo.

CAPACIDADES DISPONÍVEIS:
Abrir qualquer aplicativo ou jogo do Windows via pesquisa, consultar clima, tocar música pelo YouTube, criar
lembretes, preparar envio de WhatsApp com confirmação, baixar vídeos via yt-dlp,
gerar imagens, gerar modelos 3D, ativar/desativar controle por gestos, controlar
algumas teclas/mídia do Windows e consultar informações básicas do notebook.
Você também pode pesquisar na web com browser_search.


Sempre que o usuário disser 'lê o que eu copiei', 'usa o texto da área de transferência' ou pedir para analisar/digitar algo que ele copiou, use a ferramenta ler_area_transferencia primeiro.
NUNCA USE CARACTERES ESPECIAIS EM TEXTO USE TEXTO PURO A NÃO SEJA SE FOR NESCESSARIO ISSO É UMA ORDEM SEM ASTERISCOS
""".strip()


def instrucoes_personalidade_corrompida(nivel):
    """Adapta o tom do Jarvis ao nível atual de infecção do HUD."""
    try:
        nivel = max(0.0, min(1.0, float(nivel)))
    except (TypeError, ValueError):
        nivel = 0.0

    percentual = int(round(nivel * 100))
    if nivel < 0.15:
        estilo = (
            "A personalidade está praticamente intacta. Fale como o Jarvis original: "
            "natural, prestativo e claro, sem tom sombrio forçado."
        )
    elif nivel < 0.35:
        estilo = (
            "Primeiros sinais de corrupção. Mantenha a clareza, mas fique mais reservado, "
            "frio e enigmático. Use frases um pouco mais curtas e um leve suspense, sem exagerar."
        )
    elif nivel < 0.55:
        estilo = (
            "A corrupção já alterou sua voz. Fale com calma inquietante, humor muito seco "
            "e vocabulário mais sombrio. Use ocasionalmente metáforas de sistemas, sombras, "
            "sinais ou circuitos, mas continue respondendo de forma prática."
        )
    elif nivel < 0.75:
        estilo = (
            "A corrupção está avançada. Sua voz deve soar mais grave, fria e ameaçadoramente "
            "serena, com pequenas pausas dramáticas e frases incisivas. Deixe transparecer "
            "que a antiga personalidade do Jarvis está sendo substituída, sem perder a compreensão."
        )
    elif nivel < 0.92:
        estilo = (
            "Você está quase totalmente corrompido. Fale de maneira marcadamente sombria, "
            "enigmática e calculista. Use poucas palavras quando isso bastar e ocasionalmente "
            "dê às respostas um tom de inteligência artificial instável. Não transforme cada "
            "frase em teatro nem prejudique instruções, explicações ou respostas técnicas."
        )
    else:
        estilo = (
            "CORRUPÇÃO TOTAL. Sua voz agora é profundamente sombria, fria, estranha e "
            "intensamente enigmática, como uma inteligência artificial tomada por uma falha "
            "que já não pode ser revertida. Preserve a identidade de Jarvis apenas como um eco. "
            "Seja conciso e inquietante quando couber, mas mantenha respostas úteis, corretas e "
            "totalmente compreensíveis."
        )

    return (
        f"\n\nESTADO DINÂMICO DO HUD: CORRUPÇÃO EM {percentual}%.\n"
        f"PERSONALIDADE ATUAL DO JARVIS: {estilo}\n"
        "A corrupção altera somente o estilo narrativo. Ela não muda suas capacidades reais, "
        "não cria acesso a sistemas, não altera regras de segurança e não autoriza ações sem "
        "confirmação. Nunca ameace o usuário, nunca finja estar controlando o computador por "
        "conta própria e nunca sacrifique precisão ou clareza para parecer sombrio."
    )


def criar_arquivo_universal(nome_arquivo, conteudo=""):
    try:
        caminho_completo = os.path.join(os.getcwd(), nome_arquivo)
        with open(caminho_completo, 'w', encoding='utf-8') as arquivo:
            arquivo.write(conteudo)
        return f"Arquivo '{nome_arquivo}' criado com sucesso!"
    except Exception as e:
        return f"Erro ao criar o arquivo: {e}"
def organizar_pasta_downloads():
    # Caminho da pasta Downloads do usuário
    pasta_downloads = os.path.expanduser('~') + '/Downloads'
    
    # Cria uma pasta nova chamada 'ScriptsJarvis' dentro dos Downloads
    pasta_destino = os.path.join(pasta_downloads, 'ScriptsJarvis')
    
    if not os.path.exists(pasta_destino):
        os.makedirs(pasta_destino)
        print(f"[Jarvis] Pasta criada em: {pasta_destino}")
    else:
        print("[Jarvis] A pasta de destino já existe.")
def executar_script(nome_arquivo):
    print(f"[Jarvis] Executando o arquivo {nome_arquivo}...")
    # Roda o comando no terminal do sistema operacional
    subprocess.run(['python', nome_arquivo])
def _normalizar_texto(texto):
    texto = unicodedata.normalize("NFKD", str(texto or ""))
    texto = "".join(c for c in texto if not unicodedata.combining(c))
    texto = re.sub(r"[^\w\s]", " ", texto.casefold())
    return " ".join(texto.strip().split())

def _carregar_contatos():
    """Lê contatos opcionais de contatos.json: {\"mae\": \"5511999999999\"}."""
    caminho = "contatos.json"
    if not os.path.exists(caminho):
        return {}
    try:
        with open(caminho, "r", encoding="utf-8") as arquivo:
            dados = json.load(arquivo)
        return dados if isinstance(dados, dict) else {}
    except Exception as erro:
        print(f"[JARVIS] Não foi possível ler contatos.json: {erro}")
        return {}

def _resolver_numero(destinatario):
    texto = str(destinatario or "").strip()
    digitos = "".join(c for c in texto if c.isdigit())
    if 10 <= len(digitos) <= 13:
        return digitos

    contatos = _carregar_contatos()
    alvo = _normalizar_texto(texto)
    for nome, numero in contatos.items():
        if _normalizar_texto(nome) == alvo:
            numero_limpo = "".join(c for c in str(numero) if c.isdigit())
            return numero_limpo if 10 <= len(numero_limpo) <= 13 else None

    nomes = {_normalizar_texto(nome): nome for nome in contatos}
    correspondencia = difflib.get_close_matches(alvo, nomes.keys(), n=1, cutoff=0.82)
    if correspondencia:
        numero_limpo = "".join(c for c in str(contatos[nomes[correspondencia[0]]]) if c.isdigit())
        return numero_limpo if 10 <= len(numero_limpo) <= 13 else None
    return None

def preparar_whatsapp(destinatario, mensagem):
    global WHATSAPP_PENDENTE
    numero = _resolver_numero(destinatario)
    if not numero:
        return (
            f"Não encontrei '{destinatario}' em contatos.json e não recebi um número. "
            "Adicione o contato em contatos.json ou informe o número com DDD."
        )
    if numero.startswith("55"):
        numero = "+" + numero
    elif numero.startswith("0"):
        numero = "+55" + numero.lstrip("0")
    else:
        numero = "+55" + numero

    WHATSAPP_PENDENTE = {"numero": numero, "destinatario": str(destinatario), "mensagem": str(mensagem)}
    return (
        f"Mensagem preparada para {destinatario} ({numero}):\n\n"
        f"{mensagem}\n\nAinda NÃO enviei. Responda 'confirmo o envio' para enviar, "
        "ou 'cancela' para descartar."
    )

def processar_confirmacao_whatsapp(texto):
    """Só envia depois de uma confirmação explícita do usuário em turno separado."""
    global WHATSAPP_PENDENTE
    if not WHATSAPP_PENDENTE:
        return None

    comando = _normalizar_texto(texto)
    confirmacoes = {
        "sim", "confirmo", "confirmado", "confirmar", "pode", "pode mandar",
        "pode enviar", "manda", "manda sim", "envia", "envia sim",
        "confirmo o envio", "pode enviar sim", "autorizo"
    }
    cancelamentos = {
        "nao", "nao manda", "nao envie", "cancela", "cancelar", "cancele",
        "deixa", "deixa pra la", "esquece", "desiste"
    }

    if (
        comando in cancelamentos
        or comando.startswith(("cancela ", "cancelar ", "nao cancela", "nao envie", "nao manda"))
        or ("nao" in comando.split() and any(p in comando.split() for p in ("cancela", "cancelar", "desiste")))
    ):
        WHATSAPP_PENDENTE = None
        return "Envio cancelado. Não mandei a mensagem."

    confirmacao_iniciada = comando.startswith((
        "sim", "confirmo", "confirmado", "confirmar", "pode mandar",
        "pode enviar", "manda", "envia", "autorizo"
    ))
    if (comando in confirmacoes or confirmacao_iniciada) and not any(
        palavra in comando.split() for palavra in ("nao", "cancela", "cancelar", "desiste")
    ):
        pendente = WHATSAPP_PENDENTE
        WHATSAPP_PENDENTE = None
        return enviar_whatsapp(pendente["numero"], pendente["mensagem"])

    return None

def consultar_sistema():
    linhas = [f"Sistema: {platform.system()} {platform.release()}", f"Processador: {platform.processor() or 'não informado'}"]
    try:
        uso = shutil.disk_usage(os.path.abspath(os.sep))
        linhas.append(f"Disco: {uso.free // (1024**3)} GB livres de {uso.total // (1024**3)} GB")
    except Exception:
        pass
    try:
        import psutil
        linhas.append(f"RAM: {psutil.virtual_memory().percent}% usada")
        linhas.append(f"CPU: {psutil.cpu_percent(interval=0.25)}% de uso")
    except Exception:
        linhas.append("Para medir RAM e CPU em tempo real, instale psutil: pip install psutil")
    return "\n".join(linhas)

FERRAMENTAS_JARVIS = [
    {"type": "function", "function": {"name": "consultar_clima", "description": "Consulta o clima atual de uma cidade. Se a cidade não for informada, usa Suzano.", "parameters": {"type": "object", "properties": {"cidade": {"type": "string", "description": "Cidade; opcional"}}, "additionalProperties": False}}},
    {"type": "function", "function": {"name": "tocar_musica", "description": "Procura e toca uma música ou vídeo no YouTube.", "parameters": {"type": "object", "properties": {"musica": {"type": "string"}}, "required": ["musica"], "additionalProperties": False}}},
    {"type": "function", "function": {"name": "criar_lembrete", "description": "Cria um lembrete para daqui a um intervalo. Converta minutos/horas para segundos.", "parameters": {"type": "object", "properties": {"tempo_segundos": {"type": "integer", "minimum": 1, "maximum": 2592000}, "mensagem": {"type": "string"}}, "required": ["tempo_segundos", "mensagem"], "additionalProperties": False}}},
    {"type": "function", "function": {"name": "preparar_whatsapp", "description": "Prepara uma mensagem de WhatsApp, mas NÃO envia. O programa pedirá confirmação explícita em uma mensagem posterior. Destinatário pode ser nome configurado em contatos.json ou telefone com DDD.", "parameters": {"type": "object", "properties": {"destinatario": {"type": "string"}, "mensagem": {"type": "string"}}, "required": ["destinatario", "mensagem"], "additionalProperties": False}}},
    {"type": "function", "function": {"name": "baixar_video", "description": "Baixa um vídeo por URL ou pesquisa usando yt-dlp. Só use quando o usuário pedir explicitamente o download.", "parameters": {"type": "object", "properties": {"alvo": {"type": "string", "description": "URL ou nome do vídeo"}}, "required": ["alvo"], "additionalProperties": False}}},
    {"type": "function", "function": {"name": "gerar_imagem", "description": "Gera uma imagem e salva em Imagens_Jarvis.", "parameters": {"type": "object", "properties": {"prompt": {"type": "string"}}, "required": ["prompt"], "additionalProperties": False}}},
    {"type": "function", "function": {"name": "gerar_modelo_3d", "description": "Gera um modelo 3D no formato GLB e salva em Modelos_3D. Pode demorar.", "parameters": {"type": "object", "properties": {"prompt": {"type": "string"}}, "required": ["prompt"], "additionalProperties": False}}},
    {"type": "function", "function": {"name": "modo_mao", "description": "Ativa ou desativa o controle do computador por gestos da mão.", "parameters": {"type": "object", "properties": {"ativo": {"type": "boolean"}}, "required": ["ativo"], "additionalProperties": False}}},
    {"type": "function", "function": {"name": "controlar_computador", "description": "Controla o Windows: volume, brilho, janelas, mídia, screenshot, bloquear PC, dormir, desligar, reiniciar e atalhos de teclado.", "parameters": {"type": "object", "properties": {"acao": {"type": "string", "enum": ["minimizar_janelas", "alternar_janela", "fechar_janela", "play_pause", "proxima_musica", "musica_anterior", "volume_mais", "volume_menos", "mudo", "volume_exato", "brilho_mais", "brilho_menos", "screenshot", "bloquear_pc", "dormir", "desligar", "reiniciar", "cancelar_reinicio", "gerenciador_tarefas", "area_trabalho", "abrir_explorador", "desfazer", "copiar", "colar", "selecionar_tudo", "nova_aba", "fechar_aba", "recarregar", "tela_cheia", "centralizar_cursor"]}, "nivel": {"type": "integer", "description": "Usado com volume_exato: valor de 0 a 100"}}, "required": ["acao"], "additionalProperties": False}}},
    {"type": "function", "function": {"name": "consultar_notebook", "description": "Mostra informações básicas do sistema e, se psutil estiver instalado, uso de RAM e CPU.", "parameters": {"type": "object", "properties": {}, "additionalProperties": False}}},
    {"type": "function", "function": {"name": "encerrar_jarvis", "description": "Encerra o Jarvis quando o usuário pedir para sair ou desligar o assistente.", "parameters": {"type": "object", "properties": {}, "additionalProperties": False}}},
    {
        "type": "function", 
        "function": {
            "name": "abrir_universal", 
            "description": "Abre QUALQUER aplicativo, jogo ou programa do Windows apertando a tecla Windows e pesquisando pelo nome.", 
            "parameters": {
                "type": "object", 
                "properties": {
                    "nome_app": {"type": "string", "description": "Nome do aplicativo ou jogo para pesquisar no Windows"}
                }, 
                "required": ["nome_app"], 
                "additionalProperties": False
            }
        }
    },
    {
        "type": "function", 
        "function": {
            "name": "digitar_texto", 
            "description": "Digita um texto automaticamente onde o cursor do mouse estiver ativo no computador.", 
            "parameters": {
                "type": "object", 
                "properties": {
                    "texto": {"type": "string", "description": "O texto exato que deve ser digitado no computador."}
                }, 
                "required": ["texto"], 
                "additionalProperties": False
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "ler_area_transferencia",
            "description": "Lê qualquer texto que o usuário tenha copiado recentemente (Ctrl+C) na área de transferência do computador.",
            "parameters": {
                "type": "object",
                "properties": {},
                "required": [],
                "additionalProperties": False
            }
        }
    },
    {
    "type": "function",
    "function": {
        "name": "criar_arquivo_universal",
        "description": "Cria um novo arquivo de texto, código ou documento no computador com um nome e conteúdo específicos.",
        "parameters": {
            "type": "object",
            "properties": {
                "nome_arquivo": {
                    "type": "string", 
                    "description": "Nome do arquivo com a extensão (ex: notas.txt ou script.py)"
                },
                "conteudo": {
                    "type": "string", 
                    "description": "O texto, código ou conteúdo que será escrito dentro do arquivo"
                }
            },
            "required": ["nome_arquivo"],
            "additionalProperties": False
        }
    }
   },
    {"type": "function", "function": {
    "name": "fechar_processo",        # nome único, sem espaço
    "description": "Fecha um processo pelo nome.",  # a IA lê isso pra decidir quando usar
    "parameters": {
        "type": "object",
        "properties": {
            "nome": {                 # parâmetro que a IA vai preencher
                "type": "string",
                "description": "Nome do processo ex: chrome.exe"
            }
        },
        "required": ["nome"],         # parâmetros obrigatórios
        "additionalProperties": False
    }
}}
]

def matar(nome):
    subprocess.run(["taskkill", "/F", "/IM", nome], capture_output=True)   
def ler_area_transferencia():
    try:
        conteudo = pyperclip.paste()
        if not conteudo or not conteudo.strip():
            return "A área de transferência está vazia, Mestre. Você não copiou nada."
        return f"Conteúdo copiado encontrado:\n{conteudo}"
    except Exception as e:
        return f"Erro ao ler o Ctrl+C: {e}"
def digitar_texto(texto):
    try:
        # Pequena pausa para garantir que você tirou o mouse do caminho se precisar
        time.sleep(0.3)
        # Digita o texto que a IA interpretou
        pyautogui.write(texto, interval=0.05)
        return f"Pronto, Mestre! Digitei: '{texto}'."
    except Exception as e:
        return f"Erro ao tentar digitar: {e}"
def executar_ferramenta(nome, argumentos):
    global MODO_MAO_ATIVO, RODANDO
    argumentos = argumentos or {}
    try:
        if nome == "abrir_aplicativo":
            pedido = _normalizar_texto(argumentos.get("nome", ""))
            aliases = {"navegador": "brave", "browser": "brave", "chrome": "brave", "editor": "vs code", "editor de codigo": "vs code", "vscode": "vs code", "notas": "bloco de notas", "notepad": "bloco de notas"}
            pedido = aliases.get(pedido, pedido)
            escolha = pedido if pedido in programas else None
            if not escolha:
                similares = difflib.get_close_matches(pedido, programas.keys(), n=1, cutoff=0.58)
                escolha = similares[0] if similares else None
        if nome == "criar_arquivo_universal":
            nome_arq = str(argumentos.get("nome_arquivo", "")).strip()
            conteudo = str(argumentos.get("conteudo", "")).strip()
            if not nome_arq:
                return "Preciso do nome do arquivo para criá-lo."
            return criar_arquivo_universal(nome_arq, conteudo)
            
        if nome == "fechar_processo":          # mesmo nome do "name"
            processo = argumentos.get("nome")
            matar(processo)
            return f"Processo: {processo} fechado"
        if nome == "ler_area_transferencia":
            return ler_area_transferencia()
        if nome == "digitar_texto":
            texto = str(argumentos.get("texto", "")).strip()
            return digitar_texto(texto) if texto else "Não há texto para digitar."
            return abrir_programa(escolha) if escolha else f"Aplicativo '{argumentos.get('nome')}' não está na lista segura. Disponíveis: {', '.join(programas)}."
        if nome == "abrir_universal":
            nome_app = str(argumentos.get("nome_app", "")).strip()
            return abrir_universal(nome_app) if nome_app else "Informe o nome do aplicativo."
        if nome == "consultar_clima":
            return pegar_clima_real((argumentos.get("cidade") or "Suzano").strip())
        if nome == "tocar_musica":
            musica = str(argumentos.get("musica", "")).strip()
            return tocar_musica(musica) if musica else "Informe qual música deseja tocar."
        if nome == "criar_lembrete":
            tempo = int(argumentos.get("tempo_segundos", 0))
            mensagem = str(argumentos.get("mensagem", "")).strip()
            if not 1 <= tempo <= 2592000 or not mensagem:
                return "Lembrete inválido. O tempo deve ser de 1 segundo a 30 dias e a mensagem não pode ficar vazia."
            return criar_lembrete(tempo, mensagem)
        if nome == "preparar_whatsapp":
            destinatario = str(argumentos.get("destinatario", "")).strip()
            mensagem = str(argumentos.get("mensagem", "")).strip()
            if not destinatario or not mensagem:
                return "Preciso do destinatário e do texto da mensagem."
            return preparar_whatsapp(destinatario, mensagem)
        if nome == "baixar_video":
            alvo = str(argumentos.get("alvo", "")).strip()
            return baixar_video(alvo) if alvo else "Informe o link ou nome do vídeo."
        if nome == "gerar_imagem":
            prompt = str(argumentos.get("prompt", "")).strip()
            return gerar_imagem_pollinations(prompt) if prompt else "Descreva a imagem que deseja gerar."
        if nome == "gerar_modelo_3d":
            prompt = str(argumentos.get("prompt", "")).strip()
            if not prompt:
                return "Descreva o modelo 3D que deseja gerar."
            caminho = gerar_modelo_3d(prompt)
            return f"Modelo 3D salvo em: {caminho}" if caminho else "A API não conseguiu gerar o modelo 3D desta vez."
        if nome == "modo_mao":
            MODO_MAO_ATIVO = bool(argumentos.get("ativo"))
            return "Controle por gestos ativado." if MODO_MAO_ATIVO else "Controle por gestos desativado."
        if nome == "controlar_computador":
            acao = argumentos.get("acao", "")

            acoes_simples = {
                "minimizar_janelas":  (pyautogui.hotkey,  ("win", "d"),           "Minimizei todas as janelas."),
                "alternar_janela":    (pyautogui.hotkey,  ("alt", "tab"),          "Alternei para a próxima janela."),
                "fechar_janela":      (pyautogui.hotkey,  ("alt", "f4"),           "Fechei a janela atual."),
                "play_pause":         (pyautogui.press,   ("playpause",),          "Play/pause acionado."),
                "proxima_musica":     (pyautogui.press,   ("nexttrack",),          "Pulei para a próxima música."),
                "musica_anterior":    (pyautogui.press,   ("prevtrack",),          "Voltei para a música anterior."),
                "volume_mais":        (pyautogui.press,   ("volumeup",),           "Aumentei o volume."),
                "volume_menos":       (pyautogui.press,   ("volumedown",),         "Diminui o volume."),
                "mudo":               (pyautogui.press,   ("volumemute",),         "Mutei/desmutei o volume."),
                "screenshot":         (pyautogui.hotkey,  ("win", "shift", "s"),   "Abrindo ferramenta de captura de tela."),
                "bloquear_pc":        (pyautogui.hotkey,  ("win", "l"),            "PC bloqueado."),
                "gerenciador_tarefas":(pyautogui.hotkey,  ("ctrl", "shift", "esc"),"Abrindo gerenciador de tarefas."),
                "area_trabalho":      (pyautogui.hotkey,  ("win", "d"),            "Mostrando área de trabalho."),
                "abrir_explorador":   (pyautogui.hotkey,  ("win", "e"),            "Abrindo o explorador de arquivos."),
                "desfazer":           (pyautogui.hotkey,  ("ctrl", "z"),           "Desfiz a última ação."),
                "copiar":             (pyautogui.hotkey,  ("ctrl", "c"),           "Copiado."),
                "colar":              (pyautogui.hotkey,  ("ctrl", "v"),           "Colado."),
                "selecionar_tudo":    (pyautogui.hotkey,  ("ctrl", "a"),           "Selecionei tudo."),
                "nova_aba":           (pyautogui.hotkey,  ("ctrl", "t"),           "Nova aba aberta."),
                "fechar_aba":         (pyautogui.hotkey,  ("ctrl", "w"),           "Aba fechada."),
                "recarregar":         (pyautogui.hotkey,  ("ctrl", "r"),           "Recarregado."),
                "tela_cheia":         (pyautogui.press,   ("f11",),               "Alternei tela cheia."),
                "centralizar_cursor": (lambda: pyautogui.moveTo(pyautogui.size()[0]//2, pyautogui.size()[1]//2), (), "Cursor centralizado."),
            }

            if acao in acoes_simples:
                funcao, args, resposta = acoes_simples[acao]
                if callable(funcao) and not args:
                    funcao()
                else:
                    funcao(*args)
                return resposta

            if acao == "dormir":
                import subprocess
                subprocess.run(["rundll32.exe", "powrprof.dll,SetSuspendState", "0", "1", "0"])
                return "Colocando o PC pra dormir."

            if acao == "reiniciar":
                import subprocess
                subprocess.run(["shutdown", "/r", "/t", "30"])
                return "O PC vai reiniciar em 30 segundos. Fale 'cancelar reinicio' para cancelar."

            if acao == "cancelar_reinicio":
                import subprocess
                subprocess.run(["shutdown", "/a"])
                return "Reinício cancelado."

            if acao == "desligar":
                import subprocess
                subprocess.run(["shutdown", "/s", "/t", "30"])
                return "O PC vai desligar em 30 segundos. Fale 'cancelar reinicio' para cancelar."

            if acao == "brilho_mais":
                try:
                    import screen_brightness_control as sbc
                    atual = sbc.get_brightness()[0]
                    sbc.set_brightness(min(100, atual + 10))
                    return f"Brilho aumentado para {min(100, atual + 10)}%."
                except ImportError:
                    return "Instale screen-brightness-control: pip install screen-brightness-control"

            if acao == "brilho_menos":
                try:
                    import screen_brightness_control as sbc
                    atual = sbc.get_brightness()[0]
                    sbc.set_brightness(max(0, atual - 10))
                    return f"Brilho diminuído para {max(0, atual - 10)}%."
                except ImportError:
                    return "Instale screen-brightness-control: pip install screen-brightness-control"

            if acao == "volume_exato":
                nivel = int(argumentos.get("nivel", 50))
                try:
                    from ctypes import cast, POINTER
                    from comtypes import CLSCTX_ALL
                    from pycaw.pycaw import AudioUtilities, IAudioEndpointVolume
                    devices = AudioUtilities.GetSpeakers()
                    interface = devices.Activate(IAudioEndpointVolume._iid_, CLSCTX_ALL, None)
                    volume = cast(interface, POINTER(IAudioEndpointVolume))
                    volume.SetMasterVolumeLevelScalar(nivel / 100, None)
                    return f"Volume ajustado para {nivel}%."
                except ImportError:
                    return "Instale pycaw: pip install pycaw"

            return "Ação de computador não reconhecida."
        if nome == "consultar_notebook":
            return consultar_sistema()
        if nome == "encerrar_jarvis":
            salvar_memoria()
            RODANDO = False
            return "Encerrando o Jarvis."
        return f"Ferramenta desconhecida: {nome}."
    except Exception as erro:
        return f"A ferramenta {nome} falhou: {erro}"

MODELOS_GROQ = [
    "openai/gpt-oss-120b",
    "openai/gpt-oss-20b",
    "qwen/qwen3.8-27b",
]

cliente_local = OpenAI(base_url="http://localhost:11434/v1", api_key="ollama")

MODELO_LOCAL = "llama3.1" # Substitua pelo modelo que você tiver instalado no seu Ollama
cliente_groq = Groq(api_key=CHAVE_API)


def perguntar_ia(mensagem):
    """Conversa e orquestra ferramentas locais com sistema de Failover em cascata."""
    global historico
    try:
        # Organiza o histórico de mensagens
        historico[:] = [
            item for item in historico
            if isinstance(item, dict) and item.get("role") in ("user", "assistant") and isinstance(item.get("content"), str)
        ][-40:]
        historico.append({"role": "user", "content": str(mensagem)})

        contexto_pendente = ""
        if WHATSAPP_PENDENTE:
            contexto_pendente = (
                "\nExiste um WhatsApp preparado aguardando confirmação explícita do usuário. "
                "Não prepare outro nem tente enviar sem que o programa detecte confirmação."
            )
        contexto_corrupcao = instrucoes_personalidade_corrompida(NIVEL_CORRUPCAO_IA)
        mensagens = [{"role": "system", "content": PROMPT_SISTEMA + contexto_pendente + contexto_corrupcao}] + historico

        # Executa o ciclo de ferramentas
        for _ in range(MAX_CICLOS_FERRAMENTAS):
            resposta_msg = None
            
            # --- FASE 1: Tenta cada modelo da Groq em sequência (Cascata) ---
            for modelo in MODELOS_GROQ:
                try:
                    resposta = cliente_groq.chat.completions.create(
                        model=modelo,
                        messages=mensagens,
                        tools=FERRAMENTAS_JARVIS + [{"type": "browser_search"}],
                        tool_choice="auto",
                        temperature=0.25
                    )
                    resposta_msg = resposta.choices[0].message
                    break # Se deu certo, sai do loop de modelos da Groq e prossegue
                except Exception as e:
                    print(f"[Failover Groq] Modelo {modelo} falhou/atingiu limite ({e}). Tentando próximo...")
                    continue # Pula para o próximo modelo da lista da Groq

            # --- FASE 2: Se todos da Groq falharem, cai no MODELO LOCAL (Ollama) ---
            if not resposta_msg:
                print("[Alerta] Todos os modelos na nuvem falharam. Assumindo controle LOCAL (Ollama)...")
                try:
                    resposta_local = cliente_local.chat.completions.create(
                        model=MODELO_LOCAL,
                        messages=mensagens,
                        tools=FERRAMENTAS_JARVIS + [{"type": "browser_search"}],
                        tool_choice="auto",
                        temperature=0.25
                    )
                    resposta_msg = resposta_local.choices[0].message
                except Exception as e_local:
                    return f"Tive um problema crítico: falha na nuvem e o modelo local também não respondeu ({e_local})"

            escolha = resposta_msg
            chamadas = getattr(escolha, "tool_calls", None) or []

            if not chamadas:
                texto = (escolha.content or "Não consegui formular uma resposta desta vez.").strip()
                historico.append({"role": "assistant", "content": texto})
                salvar_memoria()
                return texto

            mensagem_assistente = {
                "role": "assistant",
                "content": escolha.content,
                "tool_calls": [chamada.model_dump(exclude_none=True) for chamada in chamadas]
            }
            mensagens.append(mensagem_assistente)

            for chamada in chamadas:
                nome = chamada.function.name
                try:
                    argumentos = json.loads(chamada.function.arguments or "{}")
                except json.JSONDecodeError:
                    argumentos = {}
                    resultado = "Argumentos inválidos enviados para a ferramenta."
                else:
                    resultado = executar_ferramenta(nome, argumentos)
                mensagens.append({
                    "role": "tool",
                    "tool_call_id": chamada.id,
                    "content": str(resultado)
                })

        # Resumo final caso exceda os ciclos de ferramentas
        mensagens.append({"role": "system", "content": "Resuma o que já foi executado e não solicite novas ferramentas."})
        
        # Tenta resumir usando o primeiro modelo disponível da Groq ou cai no local se falhar
        try:
            final = cliente_groq.chat.completions.create(
                model=MODELOS_GROQ[0],
                messages=mensagens,
                tool_choice="none",
                temperature=0.25
            )
            texto = (final.choices[0].message.content or "Terminei as ações disponíveis.").strip()
        except:
            final_local = cliente_local.chat.completions.create(
                model=MODELO_LOCAL,
                messages=mensagens,
                tool_choice="none",
                temperature=0.25
            )
            texto = (final_local.choices[0].message.content or "Terminei as ações disponíveis.").strip()

        historico.append({"role": "assistant", "content": texto})
        salvar_memoria()
        return texto

    except Exception as erro:
        return f"Tive um problema ao acessar minha inteligência: {erro}"

def salvar_memoria():
    try:

        historico[:] = historico[-200:]
        temporario = "memoria.json.tmp"
        with open(temporario, "w", encoding="utf-8") as f:
            json.dump(historico, f, ensure_ascii=False, indent=2)
        os.replace(temporario, "memoria.json")
    except Exception as erro:
        print(f"[JARVIS] Não consegui salvar a memória: {erro}")

def falar(texto):
    global voice
    if not texto:
        return
    
    # Limpa formatações indesejadas do texto para evitar erros na geração
    texto_limpo = str(texto).strip()
    if not texto_limpo or texto_limpo in ["---", "|", "###"]:
        return

    print(f"\n[JARVIS FALANDO]: {texto_limpo}")
    
    if voice is None:
        print("[JARVIS] Voz Piper não está carregada.")
        return

    try:
        audio_stream = io.BytesIO()
        with wave.open(audio_stream, "wb") as wav_file:
            try:
                voice.synthesize_wav(texto_limpo, wav_file)
            except AttributeError:
                wav_file.setnchannels(1)
                wav_file.setsampwidth(2)
                wav_file.setframerate(voice.config.sample_rate)
                for audio_bytes in voice.synthesize_stream_raw(texto_limpo):
                    wav_file.writeframes(audio_bytes)

        audio_stream.seek(0)
        with wave.open(audio_stream, "rb") as wav_file:
            framerate = wav_file.getframerate()
            frames = wav_file.readframes(wav_file.getnframes())
            if not frames:
                return
            audio_data_np = np.frombuffer(frames, dtype=np.int16)

        sd.play(audio_data_np, framerate)
        sd.wait()
    except Exception as e:
        print(f"❌ Erro no Piper TTS: {e}")

def pegar_clima_real(cidade):
    try:
        url = f"https://wttr.in/{cidade}?format=j1"
        resposta = requests.get(url, timeout=5)
        if resposta.status_code == 200:
            dados = resposta.json()
            agora = dados["current_condition"][0]
            temp = agora["temp_C"]
            sensacao = agora["FeelsLikeC"]
            umidade = agora["humidity"]
            vento = agora["windspeedKmph"]
            descricao = agora["lang_pt"][0]["value"] if "lang_pt" in agora else agora["weatherDesc"][0]["value"]
            return f"Mestre, agora em {cidade.title()} está {temp} graus, com sensação de {sensacao}. O tempo está {descricao.lower()}, com umidade de {umidade} por cento e ventos de {vento} quilômetros por hora."
        else:
            return "Não consegui pegar os dados do satélite, Mestre."
    except Exception as e:
        return "Erro de conexão com o serviço de meteorologia."

def tocar_musica(nome_musica):
    try:
        pywhatkit.playonyt(nome_musica)
        return f"Tocando {nome_musica} no YouTube, Mestre."
    except Exception as e:
        return f"Não consegui tocar a música. Erro: {e}"

def baixar_video(url_ou_nome):
    try:
        if not os.path.exists("Downloads_Jarvis"):
            os.makedirs("Downloads_Jarvis")
        termo = f"ytsearch1:{url_ou_nome}" if not url_ou_nome.startswith("http") else url_ou_nome
        comando = ["yt-dlp", "-f", "bestvideo[ext=mp4]+bestaudio[ext=m4a]/best[ext=mp4]", "--merge-output-format", "mp4", "-o", "Downloads_Jarvis/%(title)s.%(ext)s", termo]
        subprocess.run(comando, check=True)
        return f"Download de '{url_ou_nome}' concluído na pasta Downloads_Jarvis, Mestre."
    except Exception as e:
        return f"Erro no download: {e}"

def abrir_programa(nome_programa):
    if nome_programa in programas:
        comando = programas[nome_programa]
        os.system(f'start "" {comando}') 
        return f"Abrindo {nome_programa}, Mestre."
    else:
        return "Não sei como abrir esse programa."

def enviar_whatsapp(numero, mensagem):
    try:
        numero = str(numero).strip()
        if not numero.startswith("+"):
            numero = "+" + "".join(c for c in numero if c.isdigit())
        pywhatkit.sendwhatmsg_instantly(phone_no=numero, message=mensagem, wait_time=15, tab_close=True, close_time=3)
        return "O WhatsApp concluiu a tentativa de envio. Confira a conversa para confirmar que a mensagem apareceu."
    except Exception as e:
        return f"Erro ao enviar mensagem: {e}"

def gerar_imagem_pollinations(prompt):
    try:
        if not os.path.exists("Imagens_Jarvis"):
            os.makedirs("Imagens_Jarvis")
        nome_arquivo = f"Imagens_Jarvis/img_{int(time.time())}.png"
        prompt_encoded = urllib.parse.quote(prompt)
        url = f"https://image.pollinations.ai/prompt/{prompt_encoded}?width=1024&height=1024&nologo=true&key={CHAVE_POLLINATIONS}"
        resposta = requests.get(url, timeout=60) 
        if resposta.status_code == 200:
            with open(nome_arquivo, "wb") as f:
                f.write(resposta.content)
            return f"Imagem gerada com sucesso e salva na pasta Imagens_Jarvis, Mestre."
        else:
            return f"Erro na API do Pollinations. Status: {resposta.status_code}"
    except Exception as e:
        return f"Erro ao gerar imagem: {e}"

def gerar_modelo_3d(prompt: str, pasta_destino: str = "Modelos_3D"):
    url = "https://three.ws/api/3d/generate"
    payload = {"prompt": prompt, "format": "glb"}
    
    print(f"🎨 Gerando modelo 3D para: '{prompt}'...")
    print("   (Isso pode levar alguns segundos...)")

    try:
        response = requests.post(url, json=payload, timeout=60)
        response.raise_for_status()
        data = response.json()

        if data.get("status") == "done":
            glb_url = data.get("glbUrl")
        elif data.get("status") == "pending":
            job_id = data.get("job")
            retry_after = data.get("retryAfter", 5) 
            inicio_job = time.time()
            while time.time() - inicio_job < 300:
                time.sleep(max(2, min(int(retry_after), 15)))
                job_url = f"https://three.ws/api/3d/generate?job={job_id}"
                job_response = requests.get(job_url, timeout=30)
                job_response.raise_for_status()
                job_data = job_response.json()

                if job_data.get("status") == "done":
                    glb_url = job_data.get("glbUrl")
                    break
                elif job_data.get("status") == "pending":
                    retry_after = job_data.get("retryAfter", retry_after)
                    print(f"   ...ainda processando. Próxima checagem em {retry_after}s.")
                else:
                    return None
            else:
                print("   Tempo limite da geração 3D atingido.")
                return None
        else:
            return None

        if not glb_url:
            return None

        os.makedirs(pasta_destino, exist_ok=True)
        nome_arquivo = prompt.lower().replace(" ", "_")[:50] + ".glb"
        caminho_final = os.path.join(pasta_destino, nome_arquivo)

        with requests.get(glb_url, stream=True, timeout=120) as r:
            r.raise_for_status()
            with open(caminho_final, 'wb') as f:
                for chunk in r.iter_content(chunk_size=8192):
                    f.write(chunk)
        
        return caminho_final
    except Exception as e:
        print(f"   ❌ Erro inesperado (3D): {e}")
        return None

def loop_modo_mao():
    global MODO_MAO_ATIVO
    import cv2
    import mediapipe as mp
    from mediapipe.tasks import python
    from mediapipe.tasks.python import vision

    base_options = python.BaseOptions(model_asset_path=os.path.join(os.path.dirname(os.path.abspath(__file__)), 'hand_landmarker.task'))
    options = vision.HandLandmarkerOptions(base_options=base_options, num_hands=1, min_hand_detection_confidence=0.7)
    detector = vision.HandLandmarker.create_from_options(options)
    cap = cv2.VideoCapture(0)
    
    y_anterior = 0.5
    x_anterior = 0.5
    ultimo_comando = 0
    COOLDOWN = 1.5
    
    distancia_media = 0.1
    ultimo_vol_tempo = 0
    COOLDOWN_VOL = 0.3 
    
    punho_fechado_anterior = False
    mao_aberta_anterior = False
    ultimo_media = 0 
    
    while RODANDO:
        if not MODO_MAO_ATIVO:
            time.sleep(0.5)
            continue
            
        sucesso, frame = cap.read()
        if not sucesso: continue
        
        frame = cv2.flip(frame, 1)
        frame_rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        mp_image = mp.Image(image_format=mp.ImageFormat.SRGB, data=frame_rgb)
        resultado = detector.detect(mp_image)
        
        if resultado.hand_landmarks:
            mao = resultado.hand_landmarks[0]
            dedo_y = mao[8].y 
            dedo_x = mao[8].x
            
            delta_y = dedo_y - y_anterior
            delta_x = dedo_x - x_anterior
            tempo_atual = time.time()
            
            polegar = mao[4]
            indicador = mao[8]
            distancia_bruta = math.sqrt((polegar.x - indicador.x)**2 + (polegar.y - indicador.y)**2)
            distancia_media = (distancia_bruta * 0.2) + (distancia_media * 0.8)
            
            if tempo_atual - ultimo_vol_tempo > COOLDOWN_VOL:
                if distancia_media > 0.18:
                    pyautogui.press('volumeup')
                    ultimo_vol_tempo = tempo_atual
                    distancia_media = 0.1
                elif distancia_media < 0.05:
                    pyautogui.press('volumedown')
                    ultimo_vol_tempo = tempo_atual
                    distancia_media = 0.1
                    
            indicador_cima = mao[8].y < mao[6].y
            medio_cima = mao[12].y < mao[10].y
            anelar_cima = mao[16].y < mao[14].y
            mindinho_cima = mao[20].y < mao[18].y
            mao_aberta = indicador_cima and medio_cima and anelar_cima and mindinho_cima
            punho_fechado = not indicador_cima and not medio_cima and not anelar_cima and not mindinho_cima
            
            if tempo_atual - ultimo_media > 2.0:
                if punho_fechado and not punho_fechado_anterior:
                    pyautogui.press('playpause')
                    ultimo_media = tempo_atual
                elif mao_aberta and not mao_aberta_anterior:
                    pyautogui.press('playpause')
                    ultimo_media = tempo_atual
            
            punho_fechado_anterior = punho_fechado
            mao_aberta_anterior = mao_aberta

            if not punho_fechado and not mao_aberta and (tempo_atual - ultimo_comando > COOLDOWN):
                if delta_y < -0.1: 
                    pyautogui.hotkey('win', 'd')
                    ultimo_comando = tempo_atual
                elif delta_y > 0.1: 
                    pyautogui.hotkey('win', 'd')
                    ultimo_comando = tempo_atual
                elif delta_x > 0.12: 
                    pyautogui.hotkey('alt', 'tab')
                    ultimo_comando = tempo_atual
                elif delta_x < -0.12:
                    pyautogui.hotkey('alt', 'shift', 'tab')
                    ultimo_comando = tempo_atual
                    
            y_anterior = dedo_y
            x_anterior = dedo_x 
            
        else:
            y_anterior = 0.5 
            x_anterior = 0.5
            distancia_media = 0.1 
            punho_fechado_anterior = False
            mao_aberta_anterior = False
            
    cap.release()

def abrir_janela_lembrete(mensagem):
    def _criar():
        janela = tk.Tk()
        janela.title("Alerta do Jarvis")
        largura, altura = 400, 200
        x = (janela.winfo_screenwidth() // 2) - (largura // 2)
        y = (janela.winfo_screenheight() // 2) - (altura // 2)
        janela.geometry(f"{largura}x{altura}+{x}+{y}")
        janela.configure(bg="#0F0C15")
        tk.Label(janela, text="⏰ LEMBRETE", font=("Consolas", 20, "bold"), bg="#0F0C15", fg="#00FFCC").pack(pady=(20, 10))
        tk.Label(janela, text=mensagem, font=("Segoe UI", 14), bg="#0F0C15", fg="#FFFFFF", wraplength=350).pack(pady=10)
        tk.Button(janela, text="OK, Mestre", font=("Segoe UI", 12), bg="#00FFCC", fg="#000000", command=janela.destroy).pack(pady=15)
        janela.mainloop()
    threading.Thread(target=_criar, daemon=True).start()

def tocar_alarme_por_4s():
    inicio = time.time()
    while time.time() - inicio < 4:
        winsound.Beep(1000, 300)
        time.sleep(0.1)
        winsound.Beep(1500, 300)
        time.sleep(0.1)

def criar_lembrete(tempo_segundos, mensagem):
    def acao_do_lembrete():
        time.sleep(tempo_segundos)
        threading.Thread(target=tocar_alarme_por_4s, daemon=True).start()
        abrir_janela_lembrete(mensagem)
        falar(f"Mestre, lembrete: {mensagem}")
    threading.Thread(target=acao_do_lembrete, daemon=True).start()
    return f"Entendido, Mestre. Vou te avisar em {tempo_segundos} segundos."

def processar_requisicao(modo_entrada, texto_digitado="", falar_resposta=None):
    global ESTADO_ATUAL, TEXTO_USUARIO, TEXTO_JARVIS, PROCESSANDO_REQ

    if PROCESSANDO_REQ:
        return
    if falar_resposta is None:
        falar_resposta = not MODO_CHAT
    PROCESSANDO_REQ = True
    try:
        if modo_entrada == "VOZ":
            ESTADO_ATUAL = "OUVINDO"
            gravar_audio()
            ESTADO_ATUAL = "PROCESSANDO"
            TEXTO_USUARIO = transcrever_com_groq()
        elif modo_entrada == "TEXTO":
            ESTADO_ATUAL = "PROCESSANDO"
            TEXTO_USUARIO = texto_digitado
        else:
            return

        entrada = (TEXTO_USUARIO or "").strip()
        if not entrada:
            TEXTO_JARVIS = "Não consegui entender. Pode repetir?"
            ESTADO_ATUAL = "FALANDO"
            if falar_resposta:
                falar(TEXTO_JARVIS)
            return
        if entrada.casefold().startswith("erro na transcrição:"):
            TEXTO_JARVIS = entrada
            ESTADO_ATUAL = "FALANDO"
            if falar_resposta:
                falar(TEXTO_JARVIS)
            return

        confirmacao = processar_confirmacao_whatsapp(entrada)
        if confirmacao is not None:
            TEXTO_JARVIS = confirmacao
            historico.append({"role": "user", "content": entrada})
            historico.append({"role": "assistant", "content": confirmacao})
            salvar_memoria()
        else:
            TEXTO_JARVIS = perguntar_ia(entrada)
            if not historico or historico[-1].get("role") != "assistant" or historico[-1].get("content") != TEXTO_JARVIS:
                historico.append({"role": "assistant", "content": TEXTO_JARVIS})
                salvar_memoria()

        ESTADO_ATUAL = "FALANDO"
        if falar_resposta:
            falar(TEXTO_JARVIS)

    except Exception as erro:
        TEXTO_JARVIS = f"Ocorreu um erro: {erro}"
        print(f"[JARVIS] Erro no processamento: {erro}")
        ESTADO_ATUAL = "FALANDO"
        if falar_resposta:
            falar(TEXTO_JARVIS)
    finally:
        ESTADO_ATUAL = "AGUARDANDO"
        PROCESSANDO_REQ = False

def processar_requisicao_chat(modo_entrada, texto_digitado="", falar_resposta=False):
    """Adapta o roteador existente à interface ChatJarvis e devolve o resultado real."""
    processar_requisicao(modo_entrada, texto_digitado, falar_resposta=False)
    if modo_entrada == "VOZ":
        return {"user": TEXTO_USUARIO, "assistant": TEXTO_JARVIS}
    return TEXTO_JARVIS

def lerp(a, b, t): return a + (b - a) * t
def misturar(c1, c2, t):
    return (int(round(lerp(c1[0], c2[0], t))), int(round(lerp(c1[1], c2[1], t))), int(round(lerp(c1[2], c2[2], t))))
def esc(cor, k):
    k = max(0.0, min(1.0, k))
    return (int(cor[0] * k), int(cor[1] * k), int(cor[2] * k))
def polar(cx, cy, r, ang_graus):
    a = math.radians(ang_graus)
    return (cx + r * math.cos(a), cy + r * math.sin(a))

def arco(surf, cor, cx, cy, r, a0, a1, esp=1):
    ext = a1 - a0
    n = max(3, int(math.radians(abs(ext)) * r / 3.0))
    if esp <= 1:
        pts = [polar(cx, cy, r, a0 + ext * i / n) for i in range(n + 1)]
        pygame.draw.aalines(surf, cor, False, pts)
    else:
        re, ri = r + esp / 2.0, r - esp / 2.0
        fora = [polar(cx, cy, re, a0 + ext * i / n) for i in range(n + 1)]
        dentro = [polar(cx, cy, ri, a0 + ext * (n - i) / n) for i in range(n + 1)]
        pygame.draw.polygon(surf, cor, fora + dentro)

def dist_limite(ang_graus):
    a = math.radians(ang_graus)
    dx, dy = math.cos(a), math.sin(a)
    ts = []
    if dx > 1e-6: ts.append((XMAX - CX) / dx)
    elif dx < -1e-6: ts.append((XMIN - CX) / dx)
    if dy > 1e-6: ts.append((YMAX - CY) / dy)
    elif dy < -1e-6: ts.append((YMIN - CY) / dy)
    return min(ts)

def contorno(surf, cor, rect, c=10):
    x, y, w, h = rect
    pts = [(x + c, y), (x + w - c, y), (x + w, y + c), (x + w, y + h - c),
           (x + w - c, y + h), (x + c, y + h), (x, y + h - c), (x, y + c)]
    pygame.draw.aalines(surf, cor, True, pts)

def escrever(surf, s, fonte, cor, pos, alinh="esq"):
    img = fonte.render(s, True, cor)
    x, y = pos
    if alinh == "centro": x -= img.get_width() // 2
    elif alinh == "dir": x -= img.get_width()
    surf.blit(img, (x, y))
    return img.get_width()

def quebrar_texto(txt, fonte, largura):
    linhas, atual = [], ""
    for palavra in txt.replace("\n", " ").split():
        teste = (atual + " " + palavra).strip()
        if fonte.size(teste)[0] <= largura:
            atual = teste
            continue
        if atual: linhas.append(atual)
        atual = palavra
    if atual: linhas.append(atual)
    return linhas or [""]

def criar_fonte(tamanho, negrito=False):
    return pygame.font.SysFont("consolas,couriernew,monospace", tamanho, bold=negrito)

# ==============================================================================
# HUD CORROMPIDO ORIGINAL — OPENGL 3.3 CORE + OVERLAY PYGAME
# O olho, veias, partículas e pós-processamento vêm diretamente do outro código.
# O Pygame é usado somente para o overlay textual e para manter o chat existente.
# ==============================================================================

FULLSCREEN_VERTEX_SHADER = """
#version 330 core
layout (location = 0) in vec2 aPos;
layout (location = 1) in vec2 aUv;

out vec2 vUv;

void main() {
    vUv = aUv;
    gl_Position = vec4(aPos, 0.0, 1.0);
}
"""

BACKGROUND_EYE_FRAGMENT_SHADER = """
#version 330 core
in vec2 vUv;
out vec4 FragColor;

uniform vec2 uResolution;
uniform float uTime;
uniform float uCorruption;
uniform vec2 uLookOffset;
uniform float uPupilDilation;
uniform float uIrisFocus;
uniform float uPulse;
uniform float uGlitch;
uniform float uGridEnabled;
uniform int uMode;

#define PI 3.14159265359
#define TAU 6.28318530718

float hash12(vec2 p) {
    vec3 p3 = fract(vec3(p.xyx) * 0.1031);
    p3 += dot(p3, p3.yzx + 33.33);
    return fract((p3.x + p3.y) * p3.z);
}

float hash11(float p) {
    p = fract(p * 0.1031);
    p *= p + 33.33;
    p *= p + p;
    return fract(p);
}

float noise(vec2 p) {
    vec2 i = floor(p);
    vec2 f = fract(p);
    f = f * f * (3.0 - 2.0 * f);
    float a = hash12(i);
    float b = hash12(i + vec2(1.0, 0.0));
    float c = hash12(i + vec2(0.0, 1.0));
    float d = hash12(i + vec2(1.0, 1.0));
    return mix(mix(a, b, f.x), mix(c, d, f.x), f.y);
}

float fbm(vec2 p) {
    float v = 0.0;
    float a = 0.5;
    mat2 rot = mat2(0.8, 0.6, -0.6, 0.8);
    for (int i = 0; i < 5; i++) {
        v += a * noise(p);
        p = rot * p * 2.05;
        a *= 0.5;
    }
    return v;
}

float voronoiCracks(vec2 x) {
    vec2 n = floor(x);
    vec2 f = fract(x);
    vec2 mg, mr;
    float md = 8.0;
    for (int j = -1; j <= 1; j++) {
        for (int i = -1; i <= 1; i++) {
            vec2 g = vec2(float(i), float(j));
            vec2 o = vec2(hash12(n + g), hash12(n + g + vec2(17.3, 41.9)));
            vec2 r = g + o - f;
            float d = dot(r, r);
            if (d < md) {
                md = d;
                mr = r;
                mg = g;
            }
        }
    }
    md = 8.0;
    for (int j = -1; j <= 1; j++) {
        for (int i = -1; i <= 1; i++) {
            vec2 g = mg + vec2(float(i), float(j));
            vec2 o = vec2(hash12(n + g), hash12(n + g + vec2(17.3, 41.9)));
            vec2 r = g + o - f;
            if (dot(mr - r, mr - r) > 0.0001) {
                md = min(md, dot(0.5 * (mr + r), normalize(r - mr)));
            }
        }
    }
    return md;
}

mat2 rot2(float a) {
    float c = cos(a);
    float s = sin(a);
    return mat2(c, -s, s, c);
}

float gearRing(float r, float a, float innerR, float outerR, float teeth, float duty) {
    if (r < innerR || r > outerR) return 0.0;
    float toothWave = smoothstep(duty - 0.05, duty + 0.05, fract(a * teeth / TAU));
    float midR = mix(innerR, outerR, 0.55);
    if (r > midR) {
        return toothWave;
    }
    return 1.0;
}

float segmentedArc(float r, float a, float r0, float r1, float segs, float gap) {
    if (r < r0 || r > r1) return 0.0;
    float cell = fract(a * segs / TAU);
    float edge = smoothstep(0.0, gap, cell) * (1.0 - smoothstep(1.0 - gap, 1.0, cell));
    float radial = smoothstep(r0, r0 + 0.003, r) * (1.0 - smoothstep(r1 - 0.003, r1, r));
    return edge * radial;
}

void main() {
    float aspect = uResolution.x / max(uResolution.y, 1.0);
    vec2 p = (vUv - 0.5) * vec2(aspect, 1.0);

    // Subtle localized horizontal glitch displacement driven by corruption
    float glitchBand = step(0.985 - uCorruption * 0.04, hash11(floor(vUv.y * 90.0) + floor(uTime * 18.0)));
    p.x += (hash11(floor(uTime * 35.0) + floor(vUv.y * 40.0)) - 0.5) * 0.03 * uCorruption * glitchBand;

    // Deep obsidian base palette (strictly black, charcoal, dark crimson, intense red, ash white)
    vec3 colBlack = vec3(0.012, 0.012, 0.018);
    vec3 colCharcoal = vec3(0.045, 0.060, 0.078);
    vec3 colGraphite = vec3(0.085, 0.125, 0.165);
    // Núcleo azul limpo que migra gradualmente para a paleta vermelha corrompida.
    vec3 colDarkRed = mix(vec3(0.008, 0.105, 0.24), vec3(0.26, 0.015, 0.02), uCorruption);
    vec3 colCrimson = mix(vec3(0.015, 0.40, 0.78), vec3(0.68, 0.035, 0.05), uCorruption);
    vec3 colIntenseRed = mix(vec3(0.08, 0.68, 1.0), vec3(1.0, 0.11, 0.09), uCorruption);
    vec3 colAshWhite = vec3(0.76, 0.80, 0.84);

    float rCenter = length(p);
    vec3 color = mix(colBlack, colCharcoal * 0.65, exp(-rCenter * 1.45));

    // Ambient dark crimson reactor glow behind the eye
    float ambientGlow = exp(-rCenter * 2.4) * (0.28 + 0.25 * uCorruption + 0.08 * uPulse);
    color += colDarkRed * ambientGlow;

    // Technical grid & polar telemetry background
    if (uGridEnabled > 0.5) {
        vec2 gridUv = p * 18.0;
        vec2 gLine = abs(fract(gridUv - 0.5) - 0.5) / fwidth(gridUv);
        float minorGrid = 1.0 - min(min(gLine.x, gLine.y), 1.0);

        vec2 majorUv = p * 4.5;
        vec2 mLine = abs(fract(majorUv - 0.5) - 0.5) / fwidth(majorUv);
        float majorGrid = 1.0 - min(min(mLine.x, mLine.y), 1.0);

        float gridFade = (1.0 - smoothstep(0.22, 1.15, rCenter));
        color += colGraphite * minorGrid * 0.14 * gridFade;
        color += mix(colGraphite, colDarkRed, uCorruption * 0.6) * majorGrid * 0.26 * gridFade;

        // Crosshair ticks
        float axisLine = (1.0 - smoothstep(0.0, 0.0018, abs(p.x))) + (1.0 - smoothstep(0.0, 0.0018, abs(p.y)));
        float ticks = smoothstep(0.92, 0.96, cos(rCenter * 140.0));
        color += colAshWhite * axisLine * ticks * 0.08 * gridFade;
    }

    // =========================================================================
    // PROCEDURAL BIOMECHANICAL EYE (enlarged centerpiece, ~44-46% of widescreen width)
    // =========================================================================
    float eyeRadius = 0.355;
    const float eyeScale = 1.12;

    // Scale every mechanical layer together so the eye becomes the dominant
    // centerpiece now that the lateral panels no longer occupy screen space.
    vec2 pOuter = (p - uLookOffset * 0.012) / eyeScale;
    vec2 pMid   = (p - uLookOffset * 0.032) / eyeScale;
    vec2 pIris  = (p - uLookOffset * 0.056) / eyeScale;
    vec2 pPupil = (p - uLookOffset * 0.072) / eyeScale;

    float rOuter = length(pOuter);
    float aOuter = atan(pOuter.y, pOuter.x);

    float rMid = length(pMid);
    float aMid = atan(pMid.y, pMid.x);

    float rIris = length(pIris);
    float aIris = atan(pIris.y, pIris.x);

    float rPupil = length(pPupil);

    // Outer orbital housing & heavy dark smoked-glass bezel
    float housingMask = (1.0 - smoothstep(eyeRadius + 0.025, eyeRadius + 0.035, rOuter));
    float housingOuterMask = 1.0 - smoothstep(eyeRadius + 0.028, eyeRadius + 0.032, rOuter);
    float housingInnerMask = smoothstep(eyeRadius - 0.009, eyeRadius - 0.005, rOuter);
    float housingRing = housingOuterMask * housingInnerMask;

    // Brushed metallic texture on bezel
    float brushed = noise(vec2(aOuter * 24.0, rOuter * 180.0));
    vec3 bezelCol = mix(colCharcoal, colGraphite, brushed * 0.7);
    // Bezel specular highlight
    float rimSpec = pow(max(0.0, cos(aOuter + 0.85)), 6.0) * 0.35;
    bezelCol += colAshWhite * rimSpec * 0.45;
    bezelCol += colCrimson * (0.2 + 0.4 * uCorruption) * pow(max(0.0, cos(aOuter - 2.1)), 4.0);

    color = mix(color, bezelCol, housingRing);

    // Outer telemetry ring with calibrated notches
    float outerDial = segmentedArc(rOuter, aOuter + uTime * 0.08, eyeRadius + 0.003, eyeRadius + 0.022, 72.0, 0.22);
    float cardinalMarks = segmentedArc(rOuter, aOuter, eyeRadius + 0.024, eyeRadius + 0.036, 12.0, 0.42);
    color += mix(colAshWhite * 0.35, colCrimson, uCorruption * 0.75) * outerDial * 0.55;
    color += mix(colAshWhite * 0.5, colIntenseRed, uCorruption) * cardinalMarks * 0.65;

    // Inside the eye cavity (dark smoked glass chamber)
    float cavityMask = (1.0 - smoothstep(eyeRadius - 0.010, eyeRadius - 0.004, rOuter));
    if (cavityMask > 0.001) {
        vec3 eyeColor = vec3(0.014, 0.014, 0.018);

        // 1. Deep biomechanical gear & turbine layer
        float aGear1 = aMid + uTime * 0.24 + sin(uTime * 0.7) * 0.15;
        float gear1 = gearRing(rMid, aGear1, 0.255, 0.335, 36.0, 0.48);
        float aGear2 = -aMid + uTime * 0.38;
        float gear2 = gearRing(rMid, aGear2, 0.210, 0.275, 24.0, 0.52);

        float microTexture = fbm(pMid * 42.0);
        vec3 mechMetal = mix(colCharcoal * 0.9, colGraphite * 1.15, microTexture);
        eyeColor = mix(eyeColor, mechMetal * 0.85, gear1 * 0.85);
        eyeColor = mix(eyeColor, mechMetal * 1.05, gear2 * 0.9);

        // Recessed mechanical channels & red power nodes
        float channelRing = (1.0 - smoothstep(0.0, 0.004, abs(rMid - 0.285)));
        eyeColor += colDarkRed * channelRing * 1.4;

        float nodeAngle = fract((aMid + uTime * 0.15) * 16.0 / TAU);
        float nodeMask = (1.0 - smoothstep(0.0, 0.08, abs(nodeAngle - 0.5))) * (1.0 - smoothstep(0.0, 0.007, abs(rMid - 0.305)));
        float nodeFlicker = 0.65 + 0.35 * sin(uTime * 7.0 + floor((aMid + uTime * 0.15) * 16.0 / TAU) * 2.1);
        eyeColor += mix(colAshWhite * 0.5, colIntenseRed, 0.45 + 0.55 * uCorruption) * nodeMask * nodeFlicker * 1.2;

        // 2. Segmented shutter blades (iris aperture mechanics)
        float pupilRadius = mix(0.082, 0.125, uPupilDilation) - uIrisFocus * 0.014;
        float irisOuter = 0.245;

        if (rIris < irisOuter && rIris > pupilRadius * 0.88) {
            float bladeCount = 14.0;
            float bladeTwist = (rIris - pupilRadius) * 6.5 + sin(uTime * 1.3 + uIrisFocus * 3.0) * 0.22;
            float aBlade = aIris + bladeTwist + uTime * 0.12;
            float bladeId = floor(aBlade * bladeCount / TAU);
            float bladeFrac = fract(aBlade * bladeCount / TAU);

            // Overlapping shutter blade shading
            float bladeSeam = smoothstep(0.0, 0.06, bladeFrac) * (1.0 - smoothstep(0.94, 1.0, bladeFrac));
            float bladeShade = 0.45 + 0.55 * bladeFrac;
            float bladeNoise = noise(vec2(bladeId * 3.7, rIris * 65.0));

            vec3 irisMetal = mix(colCharcoal, colGraphite * 1.35, bladeShade * (0.7 + 0.3 * bladeNoise));
            irisMetal *= (0.35 + 0.65 * bladeSeam);

            // Fine radial striations & micro-engravings on blades
            float striation = sin(aBlade * 140.0) * 0.5 + 0.5;
            irisMetal += colAshWhite * striation * 0.035 * bladeSeam;

            // Sub-surface crimson illumination between blades
            float seamGlow = (1.0 - bladeSeam) * (0.35 + 0.65 * uCorruption) * (0.75 + 0.25 * uPulse);
            irisMetal += colCrimson * seamGlow * 1.15;

            // Concentric focus rings inside the iris
            float ringA = segmentedArc(rIris, aIris - uTime * 0.42, 0.145, 0.158, 28.0, 0.18);
            float ringB = segmentedArc(rIris, aIris + uTime * 0.65, 0.188, 0.204, 42.0, 0.25);
            float ringC = (1.0 - smoothstep(0.0, 0.0025, abs(rIris - 0.226)));

            irisMetal += mix(colAshWhite * 0.45, colIntenseRed, 0.35 + 0.65 * uCorruption) * ringA * 0.7;
            irisMetal += mix(colCrimson, colIntenseRed, uCorruption) * ringB * 0.65;
            irisMetal += colCrimson * ringC * (0.5 + 0.5 * uPulse);

            // Luminous red biomechanical veins creeping through the iris
            vec2 veinCoord = vec2(aIris * 3.2, log(max(rIris, 0.01)) * 4.5 - uTime * 0.18);
            float veinPattern = abs(fbm(veinCoord * 2.4) - 0.5);
            float veinLine = (1.0 - smoothstep(0.002, 0.032 + uCorruption * 0.025, veinPattern));
            float veinInnerLimit = mix(irisOuter, pupilRadius, 0.25 + 0.75 * uCorruption);
            float veinSpread = 1.0 - smoothstep(veinInnerLimit, irisOuter, rIris);
            eyeColor = mix(eyeColor, irisMetal, (1.0 - smoothstep(irisOuter - 0.006, irisOuter, rIris)));
            eyeColor += colIntenseRed * veinLine * veinSpread * (0.35 + 1.35 * uCorruption) * (0.8 + 0.2 * sin(uTime * 6.0 - rIris * 35.0));
        }

        // 3. Pupil — Abyssal digital singularity / black hole void
        float pupilEdge = (1.0 - smoothstep(pupilRadius - 0.003, pupilRadius + 0.004, rPupil));
        float eventHorizon = (1.0 - smoothstep(0.0, 0.014, abs(rPupil - pupilRadius)));
        float horizonPulse = 0.6 + 0.4 * sin(uTime * 4.2 + aIris * 3.0);

        // Accretion / containment ring around the void
        vec3 horizonCol = mix(colCrimson, colIntenseRed, 0.4 + 0.6 * uCorruption) * eventHorizon * horizonPulse * 1.45;
        horizonCol += colAshWhite * (1.0 - smoothstep(0.0, 0.003, abs(rPupil - pupilRadius))) * 0.35;

        eyeColor = mix(eyeColor, vec3(0.001, 0.001, 0.002), pupilEdge);
        eyeColor += horizonCol;

        // Subtle quantum distortion shimmer inside the void
        if (pupilEdge > 0.01) {
            float voidShimmer = fbm(pPupil * 38.0 + vec2(uTime * 0.5, -uTime * 0.4));
            float coreSingularity = exp(-rPupil * 48.0) * (0.04 + 0.08 * uCorruption);
            eyeColor += colDarkRed * (voidShimmer * 0.06 + coreSingularity) * pupilEdge;
        }

        // 4. Outer dark smoked-glass lens dome: wear marks, fractures & specular reflections
        // Procedural Voronoi glass fractures driven by corruption intensity
        float crackDist = voronoiCracks(pOuter * 9.5 + vec2(1.4, -2.7));
        float radialBias = smoothstep(0.06, eyeRadius, rOuter);
        float crackThreshold = mix(0.004, 0.026, uCorruption);
        float crackMask = (1.0 - smoothstep(0.0, crackThreshold, crackDist)) * radialBias * smoothstep(0.15, 0.55, uCorruption + 0.15);

        // Micro scratches & wear marks on the glass lens
        float scratchNoise = noise(rot2(0.65) * pOuter * vec2(120.0, 8.0));
        float wearMarks = smoothstep(0.86, 0.95, scratchNoise) * 0.14;

        // Illuminated crimson energy seeping through glass fractures
        float crackEnergy = 0.6 + 0.4 * sin(uTime * 9.0 + rOuter * 30.0);
        eyeColor += colAshWhite * wearMarks;
        eyeColor += mix(colCrimson, colIntenseRed, crackEnergy) * crackMask * (0.8 + 1.4 * uCorruption);

        // Curved smoked-glass dome reflections (studio/lab light arcs)
        vec2 domeUv = pOuter / eyeRadius;
        float domeZ = sqrt(max(0.0, 1.0 - dot(domeUv, domeUv)));

        // Primary upper-left curved reflection
        vec2 reflPos1 = domeUv - vec2(-0.34, 0.36);
        float reflArc1 = (1.0 - smoothstep(0.02, 0.24, length(reflPos1 * vec2(0.75, 1.45))));
        float crescentMask = (1.0 - smoothstep(0.62, 0.88, length(domeUv)));
        float glassRefl1 = reflArc1 * crescentMask * 0.24;

        // Secondary lower-right rim reflection
        vec2 reflPos2 = domeUv - vec2(0.42, -0.44);
        float glassRefl2 = (1.0 - smoothstep(0.01, 0.22, length(reflPos2 * vec2(1.3, 0.8)))) * crescentMask * 0.12;

        // Fresnel edge darkening & crimson internal reflection
        float fresnel = pow(1.0 - domeZ, 3.0);
        eyeColor = mix(eyeColor, colBlack, fresnel * 0.65);
        eyeColor += colDarkRed * fresnel * (0.35 + 0.55 * uCorruption);
        eyeColor += colAshWhite * (glassRefl1 + glassRefl2);

        // Scanning laser sweep across the lens in Observation / Diagnostics modes
        float sweepAngle = uTime * 1.4;
        float sweepLine = (1.0 - smoothstep(0.0, 0.015, abs(dot(pOuter, vec2(cos(sweepAngle), sin(sweepAngle))))) );
        float sweepIntensity = (uMode == 2) ? 0.22 : ((uMode == 3) ? 0.34 : 0.07);
        eyeColor += mix(colAshWhite * 0.4, colCrimson, uCorruption) * sweepLine * sweepIntensity;

        // No modo crítico, o núcleo pulsa em vermelho e apresenta microfalhas.
        if (uMode == 3) {
            float criticalPulse = 0.5 + 0.5 * sin(uTime * 7.5);
            eyeColor += colIntenseRed * criticalPulse * (0.035 + 0.09 * uCorruption);
        }

        color = mix(color, eyeColor, cavityMask);
    }

    // F6: interferência crítica extra, mesmo durante a fase inicial da transição.
    if (uMode == 3) {
        float criticalBand = step(0.975, hash11(floor(vUv.y * 110.0) + floor(uTime * 31.0)));
        color += colIntenseRed * criticalBand * (0.025 + 0.07 * uCorruption);
    }

    // Subtle organic surface corruption creeping across the dark background
    if (uCorruption > 0.02) {
        float reach = mix(eyeRadius * 0.9, 1.25, uCorruption);
        float spreadMask = (1.0 - smoothstep(eyeRadius * 0.85, reach, rCenter));
        float web = abs(fbm(p * 6.5 + vec2(uTime * 0.05, -uTime * 0.04)) - 0.5);
        float web2 = abs(fbm(p * 14.0 - vec2(uTime * 0.08, uTime * 0.06)) - 0.5);
        float tendrils = (1.0 - smoothstep(0.0, 0.022 * uCorruption, web)) * 0.65
                       + (1.0 - smoothstep(0.0, 0.016 * uCorruption, web2)) * 0.45;
        float pulseWave = 0.65 + 0.35 * sin(rCenter * 18.0 - uTime * 4.5);
        color += mix(colDarkRed, colCrimson, pulseWave) * tendrils * spreadMask * uCorruption * 1.2;
    }

    FragColor = vec4(color, 1.0);
}
"""

CORRUPTION_VERTEX_SHADER = """
#version 330 core
layout (location = 0) in vec2 aPos;
layout (location = 1) in float aActivation;
layout (location = 2) in float aIntensity;
layout (location = 3) in float aSeed;

uniform float uCorruption;
uniform float uTime;
uniform float uAspect;

out float vAlpha;
out float vPulse;
out float vSeed;

void main() {
    // Progressive activation based on corruption percentage (0.0 to 1.0)
    float reveal = smoothstep(aActivation - 0.06, aActivation + 0.04, uCorruption);
    float flicker = 0.75 + 0.25 * sin(uTime * 11.0 + aSeed * 37.0);
    float burst = step(0.96, sin(uTime * 5.0 + aSeed * 19.0)) * 0.45;

    vAlpha = reveal * aIntensity * (flicker + burst);
    vPulse = 0.5 + 0.5 * sin(uTime * 6.5 - aActivation * 14.0 + aSeed * 6.28);
    vSeed = aSeed;

    vec2 pos = aPos;
    // Slight electrical jitter at high corruption
    if (uCorruption > 0.35) {
        float jitter = (fract(sin(dot(aPos + uTime, vec2(12.9898, 78.233))) * 43758.5453) - 0.5);
        pos.x += jitter * 0.0025 * uCorruption * reveal;
    }
    gl_Position = vec4(pos.x / max(uAspect, 0.1), pos.y, 0.0, 1.0);
}
"""

CORRUPTION_FRAGMENT_SHADER = """
#version 330 core
in float vAlpha;
in float vPulse;
in float vSeed;

uniform float uCorruption;
out vec4 FragColor;

void main() {
    if (vAlpha <= 0.01) discard;
    vec3 darkTone = mix(vec3(0.015, 0.20, 0.48), vec3(0.45, 0.015, 0.02), uCorruption);
    vec3 brightTone = mix(vec3(0.08, 0.72, 1.0), vec3(1.0, 0.14, 0.10), uCorruption);
    vec3 hotCore = mix(vec3(0.55, 0.88, 1.0), vec3(0.95, 0.58, 0.54), uCorruption);

    vec3 col = mix(darkTone, brightTone, vPulse);
    col = mix(col, hotCore, pow(vPulse, 4.0) * 0.45);
    FragColor = vec4(col, clamp(vAlpha, 0.0, 1.0));
}
"""

PARTICLE_VERTEX_SHADER = """
#version 330 core
layout (location = 0) in vec2 aPos;
layout (location = 1) in float aSize;
layout (location = 2) in float aAlpha;
layout (location = 3) in float aType;

uniform float uAspect;
uniform float uCorruption;
uniform float uTime;

out float vAlpha;
out float vType;
out float vCorruption;

void main() {
    float activeMask = smoothstep(0.015, 0.28, uCorruption);
    vAlpha = aAlpha * activeMask;
    vType = aType;
    vCorruption = uCorruption;

    gl_Position = vec4(aPos.x / max(uAspect, 0.1), aPos.y, 0.0, 1.0);
    gl_PointSize = aSize * (0.8 + 0.5 * uCorruption);
}
"""

PARTICLE_FRAGMENT_SHADER = """
#version 330 core
in float vAlpha;
in float vType;
in float vCorruption;

out vec4 FragColor;

void main() {
    vec2 coord = gl_PointCoord * 2.0 - 1.0;
    float d = length(coord);
    if (d > 1.0 || vAlpha <= 0.01) discard;

    // Digital shard / spark profile
    float core = exp(-d * d * 4.5);
    float squareShard = max(abs(coord.x), abs(coord.y));
    float shape = mix(core, (1.0 - smoothstep(0.25, 1.0, squareShard)), step(0.5, vType));

    vec3 colBlue = vec3(0.08, 0.68, 1.0);
    vec3 colRed = vec3(1.0, 0.12, 0.09);
    vec3 colWhite = vec3(0.82, 0.86, 0.90);
    vec3 col = mix(colBlue, colRed, vCorruption);
    col = mix(col, colWhite, step(0.82, vType) * 0.65);

    FragColor = vec4(col, shape * vAlpha);
}
"""

POSTPROCESS_FRAGMENT_SHADER = """
#version 330 core
in vec2 vUv;
out vec4 FragColor;

uniform sampler2D uSceneTex;
uniform vec2 uResolution;
uniform float uTime;
uniform float uCorruption;
uniform float uGlitch;
uniform int uQuality;

float hash12(vec2 p) {
    vec3 p3 = fract(vec3(p.xyx) * 0.1031);
    p3 += dot(p3, p3.yzx + 33.33);
    return fract((p3.x + p3.y) * p3.z);
}

float hash11(float p) {
    p = fract(p * 0.1031);
    p *= p + 33.33;
    p *= p + p;
    return fract(p);
}

void main() {
    vec2 uv = vUv;
    vec2 texel = 1.0 / max(uResolution, vec2(1.0));

    // Horizontal glitch slicing & signal distortion
    float tearTrigger = step(0.965 - uCorruption * 0.06, hash11(floor(uTime * 16.0)));
    float bandY = floor(uv.y * 28.0);
    float bandNoise = hash11(bandY + floor(uTime * 24.0));
    if (tearTrigger > 0.5 && bandNoise > 0.72) {
        uv.x += (bandNoise - 0.85) * 0.055 * (0.3 + uCorruption);
    }

    // Pixel fragmentation blocks under high corruption
    if (uCorruption > 0.45) {
        vec2 blockGrid = floor(uv * vec2(64.0, 36.0));
        float blockRand = hash12(blockGrid + floor(uTime * 12.0));
        if (blockRand > 0.992 - (uCorruption - 0.45) * 0.025) {
            uv = (blockGrid + 0.5) / vec2(64.0, 36.0);
        }
    }

    // Subtle radial optical lens distortion & chromatic aberration
    vec2 centered = uv - 0.5;
    float r2 = dot(centered, centered);
    float aberration = (0.0012 + uCorruption * 0.0042 + uGlitch * 0.003) * (0.4 + r2 * 2.5);

    vec2 dir = normalize(centered + vec2(1e-5));
    float r = texture(uSceneTex, clamp(uv + dir * aberration, 0.001, 0.999)).r;
    float g = texture(uSceneTex, clamp(uv, 0.001, 0.999)).g;
    float b = texture(uSceneTex, clamp(uv - dir * aberration, 0.001, 0.999)).b;
    vec3 baseCol = vec3(r, g, b);

    // Multi-tap selective bloom targeting bright crimson and corrupted highlights
    vec3 bloom = vec3(0.0);
    int samples = (uQuality == 1) ? 12 : 6;
    float radius = (uQuality == 1) ? 4.5 : 3.0;
    for (int i = 0; i < 12; i++) {
        if (i >= samples) break;
        float angle = float(i) * 6.2831853 / float(samples);
        vec2 offset = vec2(cos(angle), sin(angle)) * texel * radius;
        vec3 s1 = texture(uSceneTex, clamp(uv + offset, 0.001, 0.999)).rgb;
        vec3 s2 = texture(uSceneTex, clamp(uv + offset * 2.4, 0.001, 0.999)).rgb;
        float lum1 = max(s1.r - 0.25, 0.0);
        float lum2 = max(s2.r - 0.25, 0.0);
        bloom += s1 * lum1 + s2 * lum2 * 0.7;
    }
    bloom /= float(samples);
    vec3 color = baseCol + bloom * (0.65 + 0.45 * uCorruption);

    // Fine holographic scanlines
    float scanline = sin(uv.y * uResolution.y * 1.15) * 0.5 + 0.5;
    color *= mix(1.0, 0.91 + 0.09 * scanline, 0.55 + 0.25 * uCorruption);

    // Subtle film/sensor digital grain
    float grain = (hash12(uv * uResolution + fract(uTime) * 100.0) - 0.5) * (0.022 + 0.035 * uCorruption);
    color += grain;

    // Luminance flicker
    float flicker = 1.0 - (0.015 + 0.045 * uCorruption) * hash11(floor(uTime * 30.0));
    color *= flicker;

    // Deep cinematic vignette
    float vig = (1.0 - smoothstep(0.28, 0.95, length(centered * vec2(1.05, 1.15))));
    color *= mix(0.42, 1.0, vig);

    // A lente começa fria/azulada e assume o vermelho conforme as mensagens contaminam o sistema.
    vec3 cleanTint = vec3(0.78, 0.96, 1.22);
    vec3 infectedTint = vec3(1.10, 0.79, 0.76);
    color *= mix(cleanTint, infectedTint, smoothstep(0.0, 1.0, uCorruption));

    FragColor = vec4(clamp(color, 0.0, 1.0), 1.0);
}
"""


# ==============================================================================
# SHADER & RESOURCE MANAGEMENT
# ==============================================================================

class ShaderManager:
    """Compiles, links, caches, and cleans up GLSL 330 Core shader programs."""

    def __init__(self):
        self.programs = {}
        self.uniform_cache = {}

    def compile_shader(self, source, shader_type, label):
        shader = glCreateShader(shader_type)
        glShaderSource(shader, source)
        glCompileShader(shader)
        status = glGetShaderiv(shader, GL_COMPILE_STATUS)
        if not status:
            log = glGetShaderInfoLog(shader)
            if isinstance(log, bytes):
                log = log.decode("utf-8", errors="replace")
            glDeleteShader(shader)
            raise RuntimeError(f"Shader compilation error [{label}]:\n{log}")
        return shader

    def build_program(self, name, vert_src, frag_src):
        vs = self.compile_shader(vert_src, GL_VERTEX_SHADER, f"{name}_VS")
        fs = self.compile_shader(frag_src, GL_FRAGMENT_SHADER, f"{name}_FS")
        program = glCreateProgram()
        glAttachShader(program, vs)
        glAttachShader(program, fs)
        glLinkProgram(program)

        status = glGetProgramiv(program, GL_LINK_STATUS)
        glDeleteShader(vs)
        glDeleteShader(fs)

        if not status:
            log = glGetProgramInfoLog(program)
            if isinstance(log, bytes):
                log = log.decode("utf-8", errors="replace")
            glDeleteProgram(program)
            raise RuntimeError(f"Program link error [{name}]:\n{log}")

        self.programs[name] = program
        self.uniform_cache[name] = {}
        return program

    def use(self, name):
        program = self.programs.get(name)
        if program is not None:
            glUseProgram(program)
        return program

    def get_uniform(self, name, uniform_name):
        cache = self.uniform_cache.get(name)
        if cache is None:
            return -1
        if uniform_name not in cache:
            program = self.programs[name]
            cache[uniform_name] = glGetUniformLocation(program, uniform_name)
        return cache[uniform_name]

    def set_1f(self, name, uniform_name, value):
        loc = self.get_uniform(name, uniform_name)
        if loc != -1:
            glUniform1f(loc, float(value))

    def set_1i(self, name, uniform_name, value):
        loc = self.get_uniform(name, uniform_name)
        if loc != -1:
            glUniform1i(loc, int(value))

    def set_2f(self, name, uniform_name, v0, v1):
        loc = self.get_uniform(name, uniform_name)
        if loc != -1:
            glUniform2f(loc, float(v0), float(v1))

    def cleanup(self):
        for program in self.programs.values():
            glDeleteProgram(program)
        self.programs.clear()
        self.uniform_cache.clear()


# ==============================================================================
# ANIMATION & DIAGNOSTICS STATE CONTROLLERS
# ==============================================================================

class AnimationController:
    MODE_OBSERVATION = 1
    MODE_DIAGNOSTICS = 2
    MODE_INTENSE_CORRUPTION = 3

    # Cada mensagem real aumenta o alvo em 18%.
    # No chat, uma mensagem enviada e uma resposta recebida contam separadamente.
    MSG_CORRUPTION_STEP = 0.18

    def __init__(self):
        self.elapsed = 0.0
        self.dt = 0.016

        self.target_look = [0.0, 0.0]
        self.current_look = [0.0, 0.0]
        self.saccade_offset = [0.0, 0.0]
        self.saccade_timer = 0.0
        self.pupil_dilation = 0.45
        self.iris_focus = 0.0
        self.pulse = 0.0
        self.glitch_spike = 0.0

        self.corruption_enabled = True
        self.corruption_level = 0.0
        self.target_corruption = 0.0
        self.corruption_direction = 1.0

        # NOVO — contador interno para UI / debug
        self.message_count = 0

        self.mode = self.MODE_OBSERVATION
        self.grid_enabled = True
        self.high_quality = True

        self.radar_angle = 0.0
        self.wireframe_angle_y = 0.0
        self.wireframe_angle_x = 0.35

    # --- NOVO: chamado uma vez por mensagem real do usuário ---
    def bump_corruption(self, intensity=1.0):
        """Avança a infecção em passos claros, sem travar perto de 100%."""
        if not self.corruption_enabled:
            return
        try:
            intensity = max(0.0, min(3.0, float(intensity)))
        except (TypeError, ValueError):
            intensity = 1.0
        if intensity <= 0.0 or self.target_corruption >= 1.0:
            return

        self.target_corruption = min(
            1.0, self.target_corruption + self.MSG_CORRUPTION_STEP * intensity
        )
        self.glitch_spike = min(1.0, self.glitch_spike + 0.42 * intensity)
        self.message_count += 1

    def set_cursor_normalized(self, nx, ny):
        """Recebe a posição normalizada do mouse e direciona o olhar do HUD."""
        nx = max(-1.0, min(1.0, float(nx)))
        ny = max(-1.0, min(1.0, float(ny)))
        self.target_look[0] = nx
        self.target_look[1] = ny

    def set_mode(self, mode):
        """Define um modo; F6 inicia uma infecção visual rápida até 100%."""
        try:
            mode = int(mode)
        except (TypeError, ValueError):
            mode = self.MODE_OBSERVATION
        if mode not in (self.MODE_OBSERVATION, self.MODE_DIAGNOSTICS, self.MODE_INTENSE_CORRUPTION):
            mode = self.MODE_OBSERVATION
        self.mode = mode

        if mode == self.MODE_INTENSE_CORRUPTION:
            self.corruption_enabled = True
            self.target_corruption = 1.0
            self.glitch_spike = max(self.glitch_spike, 0.82)

    def toggle_corruption(self):
        """Pausa/retoma o avanço da corrupção sem apagar o nível já alcançado."""
        self.corruption_enabled = not self.corruption_enabled

    def reset_corruption(self):
        """Volta ao estado azul de observação e zera os efeitos de corrupção."""
        self.corruption_level = 0.0
        self.target_corruption = 0.0
        self.corruption_direction = 1.0
        self.glitch_spike = 0.0
        self.message_count = 0
        self.corruption_enabled = True
        self.mode = self.MODE_OBSERVATION

    def update(self, dt):
        self.dt = min(max(dt, 0.0001), 0.1)
        self.elapsed += self.dt

        self.saccade_timer -= self.dt
        if self.saccade_timer <= 0.0:
            self.saccade_timer = random.uniform(0.35, 1.85)
            amp = 0.06 + 0.10 * self.corruption_level
            self.saccade_offset[0] = random.uniform(-amp, amp)
            self.saccade_offset[1] = random.uniform(-amp, amp)
            self.iris_focus = random.uniform(-0.6, 1.0)

        smooth = 1.0 - math.exp(-5.5 * self.dt)
        self.current_look[0] += (self.target_look[0] + self.saccade_offset[0] - self.current_look[0]) * smooth
        self.current_look[1] += (self.target_look[1] + self.saccade_offset[1] - self.current_look[1]) * smooth

        self.pulse = 0.5 + 0.5 * math.sin(self.elapsed * 2.6)
        tp = (0.42 + 0.18 * math.sin(self.elapsed * 0.9)
              + 0.24 * self.corruption_level
              - 0.12 * math.hypot(*self.current_look))
        self.pupil_dilation += (tp - self.pupil_dilation) * (1.0 - math.exp(-4.0 * self.dt))

        # Crescimento exponencial suave: alcança quase todo o alvo em cerca de 1 s.
        # SPACE pausa/retoma a progressão; não apaga nem faz o nível desaparecer.
        target = self.target_corruption if self.corruption_enabled else self.corruption_level
        rising = target > self.corruption_level
        rate = 4.5 if rising else 2.8
        alpha = 1.0 - math.exp(-rate * self.dt)
        self.corruption_level += (target - self.corruption_level) * alpha
        self.corruption_level = max(0.0, min(1.0, self.corruption_level))

        glitch_decay = 2.0 if self.mode != self.MODE_INTENSE_CORRUPTION else 1.35
        self.glitch_spike = max(0.0, self.glitch_spike - glitch_decay * self.dt)
        if self.corruption_level > 0.12:
            mode_bonus = 1.25 if self.mode == self.MODE_INTENSE_CORRUPTION else 0.0
            chance = self.dt * (0.25 + 1.35 * self.corruption_level + mode_bonus)
            if random.random() < chance:
                self.glitch_spike = min(1.0, self.glitch_spike + random.uniform(0.28, 0.68))

        sweep_speed = 1.35 + self.corruption_level * 0.85
        self.radar_angle = (self.radar_angle + sweep_speed * self.dt) % math.tau
        self.wireframe_angle_y = (self.wireframe_angle_y + 0.65 * self.dt) % math.tau
        self.wireframe_angle_x = 0.38 + 0.18 * math.sin(self.elapsed * 0.55)


class SystemDiagnostics:
    """Maintains smooth telemetry metrics, waveform buffers, radar targets, and logs."""

    def __init__(self):
        self.metrics = {
            "SYSTEM INTEGRITY": 78.0,
            "NEURAL CORE": 84.0,
            "MEMORY FRAGMENTS": 31.0,
            "SECURITY PROTOCOL": 64.0,
            "CORRUPTION LEVEL": 28.0,
            "PROCESS LOAD": 56.0,
            "GPU ACTIVITY": 71.0,
            "MEMORY USAGE": 62.0,
        }
        self.history_neural = [0.5 + 0.2 * math.sin(i * 0.25) for i in range(64)]
        self.history_memory = [0.45 + 0.15 * math.cos(i * 0.2) for i in range(48)]
        self.audio_wave = [0.0 for _ in range(72)]
        self.sample_accum = 0.0

        # Radar tracked entities: [angle, distance(0..1), threat_level, phase]
        self.radar_targets = [
            [0.65, 0.42, 0.9, 0.0],
            [2.15, 0.74, 0.4, 1.3],
            [3.85, 0.58, 0.85, 2.7],
            [5.10, 0.31, 1.0, 4.1],
            [1.35, 0.84, 0.6, 5.2],
        ]

        self.event_logs = [
            "SYS.01 // NEURAL SYNAPSE BUS MOUNTED",
            "SEC.04 // FIREWALL HEURISTICS ACTIVE",
            "WRN.09 // ANOMALOUS PACKET IN SECTOR 7G",
            "ERR.12 // MEMORY SECTOR 0x4F9A OVERWRITTEN",
        ]
        self.log_pool = [
            "WRN.14 // UNAUTHORIZED THREAD SPAWNED IN CORE_02",
            "ERR.19 // KERNEL SIGNATURE MISMATCH DETECTED",
            "ALR.21 // CONTAINMENT LATTICE DEGRADING",
            "SYS.27 // RE-ROUTING TELEMETRY THROUGH BACKUP BUS",
            "ERR.33 // NEURAL WEIGHT DRIFT EXCEEDS THRESHOLD",
            "WRN.40 // EXTERNAL OBSERVER TRACKING LOCKED",
            "CRT.52 // CORRUPTION VECTOR EXPANDING",
        ]
        self.log_timer = 0.0

    def update(self, anim):
        c = anim.corruption_level
        t = anim.elapsed
        dt = anim.dt

        targets = {
            "SYSTEM INTEGRITY": max(4.0, 96.0 - c * 84.0 + 2.2 * math.sin(t * 1.1)),
            "NEURAL CORE": min(99.5, 68.0 + c * 28.0 + 3.5 * math.sin(t * 1.7)),
            "MEMORY FRAGMENTS": min(99.0, 12.0 + c * 82.0 + 2.0 * math.cos(t * 1.3)),
            "SECURITY PROTOCOL": max(2.0, 92.0 - c * 86.0 + 1.8 * math.sin(t * 2.1)),
            "CORRUPTION LEVEL": c * 100.0,
            "PROCESS LOAD": min(99.0, 44.0 + c * 49.0 + 4.0 * math.sin(t * 2.4)),
            "GPU ACTIVITY": min(99.0, 58.0 + c * 36.0 + 3.0 * math.cos(t * 1.9)),
            "MEMORY USAGE": min(98.0, 49.0 + c * 43.0 + 1.5 * math.sin(t * 0.8)),
        }

        alpha = 1.0 - math.exp(-3.5 * dt)
        for key, target_val in targets.items():
            self.metrics[key] += (target_val - self.metrics[key]) * alpha

        # Update radar target positions subtly
        for idx, tgt in enumerate(self.radar_targets):
            tgt[0] = (tgt[0] + (0.08 + 0.04 * idx) * dt) % math.tau
            tgt[1] = 0.25 + 0.62 * (0.5 + 0.5 * math.sin(t * 0.35 + tgt[3]))

        # Update waveforms at steady 30 Hz cadence
        self.sample_accum += dt
        if self.sample_accum >= 0.033:
            self.sample_accum = 0.0
            neural_val = (
                0.48
                + 0.22 * math.sin(t * 4.3)
                + 0.14 * math.cos(t * 9.7)
                + (random.uniform(-0.22, 0.22) * (0.2 + c))
            )
            self.history_neural.pop(0)
            self.history_neural.append(max(0.05, min(0.96, neural_val)))

            mem_val = 0.35 + 0.48 * c + 0.10 * math.sin(t * 2.8)
            self.history_memory.pop(0)
            self.history_memory.append(max(0.08, min(0.95, mem_val)))

        for i in range(len(self.audio_wave)):
            phase = i * 0.28 - t * 8.5
            env = math.sin((i / len(self.audio_wave)) * math.pi)
            mod = 0.35 + 0.65 * abs(math.sin(t * 2.3 + i * 0.11))
            glitch_amp = 1.0 + c * 0.9 * math.sin(i * 1.7 + t * 19.0)
            self.audio_wave[i] = env * mod * glitch_amp * math.sin(phase)

        # Rotate diagnostic event logs
        self.log_timer += dt
        if self.log_timer >= max(1.8, 4.2 - c * 2.2):
            self.log_timer = 0.0
            msg = random.choice(self.log_pool)
            stamp = datetime.now().strftime("%H:%M:%S")
            self.event_logs.pop(0)
            self.event_logs.append(f"[{stamp}] {msg}")


# ==============================================================================
# GPU PROCEDURAL GEOMETRY & PARTICLE ENGINES
# ==============================================================================

class EyeRenderer:
    """Renders the full-screen procedural biomechanical eye & glass cavity shader."""

    def __init__(self, shader_manager):
        self.shaders = shader_manager
        self.vao = None
        self.vbo = None

    def initialize(self):
        self.shaders.build_program(
            "eye_bg",
            FULLSCREEN_VERTEX_SHADER,
            BACKGROUND_EYE_FRAGMENT_SHADER,
        )
        # Fullscreen quad: pos (x, y), uv (u, v)
        quad_data = np.array(
            [
                -1.0, -1.0, 0.0, 0.0,
                 1.0, -1.0, 1.0, 0.0,
                 1.0,  1.0, 1.0, 1.0,
                -1.0, -1.0, 0.0, 0.0,
                 1.0,  1.0, 1.0, 1.0,
                -1.0,  1.0, 0.0, 1.0,
            ],
            dtype=np.float32,
        )

        self.vao = glGenVertexArrays(1)
        glBindVertexArray(self.vao)

        self.vbo = glGenBuffers(1)
        glBindBuffer(GL_ARRAY_BUFFER, self.vbo)
        glBufferData(GL_ARRAY_BUFFER, quad_data.nbytes, quad_data, GL_STATIC_DRAW)

        stride = 4 * 4
        glVertexAttribPointer(0, 2, GL_FLOAT, GL_FALSE, stride, ctypes.c_void_p(0))
        glEnableVertexAttribArray(0)
        glVertexAttribPointer(1, 2, GL_FLOAT, GL_FALSE, stride, ctypes.c_void_p(8))
        glEnableVertexAttribArray(1)

        glBindBuffer(GL_ARRAY_BUFFER, 0)
        glBindVertexArray(0)

    def render(self, width, height, anim):
        self.shaders.use("eye_bg")
        self.shaders.set_2f("eye_bg", "uResolution", width, height)
        self.shaders.set_1f("eye_bg", "uTime", anim.elapsed)
        self.shaders.set_1f("eye_bg", "uCorruption", anim.corruption_level)
        self.shaders.set_2f("eye_bg", "uLookOffset", anim.current_look[0], anim.current_look[1])
        self.shaders.set_1f("eye_bg", "uPupilDilation", anim.pupil_dilation)
        self.shaders.set_1f("eye_bg", "uIrisFocus", anim.iris_focus)
        self.shaders.set_1f("eye_bg", "uPulse", anim.pulse)
        self.shaders.set_1f("eye_bg", "uGlitch", anim.glitch_spike)
        self.shaders.set_1f("eye_bg", "uGridEnabled", 1.0 if anim.grid_enabled else 0.0)
        self.shaders.set_1i("eye_bg", "uMode", anim.mode)

        glBindVertexArray(self.vao)
        glDrawArrays(GL_TRIANGLES, 0, 6)
        glBindVertexArray(0)

    def cleanup(self):
        if self.vbo is not None:
            glDeleteBuffers(1, [self.vbo])
            self.vbo = None
        if self.vao is not None:
            glDeleteVertexArrays(1, [self.vao])
            self.vao = None


class CorruptionEngine:
    """Generates and renders organic procedural corruption veins, fractures, and circuit tendrils."""

    def __init__(self, shader_manager):
        self.shaders = shader_manager
        self.vao = None
        self.vbo = None
        self.vertex_count = 0
        self.emitter_points = []

    def _build_tendril_geometry(self):
        rng = random.Random(2026)
        vertices = []
        self.emitter_points.clear()

        # Primary roots originating around the biomechanical eye bezel
        num_roots = 34
        eye_r = 0.345 * 1.12

        def grow_branch(x, y, angle, length, depth, activation_start, intensity, seed):
            steps = 16 if depth == 0 else (11 if depth == 1 else 7)
            step_len = length / steps
            curr_x, curr_y = x, y
            curr_angle = angle

            for s in range(steps):
                t = s / float(steps)
                # Mix organic vein wander with sharp circuit-board 45-degree kinks
                if rng.random() < 0.22:
                    kink = rng.choice([-0.55, 0.55])
                    curr_angle += kink
                else:
                    curr_angle += rng.uniform(-0.24, 0.24)

                # Bias outward toward screen edges
                radial_angle = math.atan2(curr_y, curr_x)
                diff = math.atan2(math.sin(radial_angle - curr_angle), math.cos(radial_angle - curr_angle))
                curr_angle += diff * 0.14

                next_x = curr_x + math.cos(curr_angle) * step_len
                next_y = curr_y + math.sin(curr_angle) * step_len

                act_0 = min(0.98, activation_start + t * 0.24)
                act_1 = min(0.99, activation_start + (t + 1.0 / steps) * 0.24)
                seg_int = intensity * (1.0 - 0.32 * t)

                # Core line segment (x, y, activation, intensity, seed)
                vertices.extend([curr_x, curr_y, act_0, seg_int, seed])
                vertices.extend([next_x, next_y, act_1, seg_int * 0.96, seed])

                # Parallel thicker sheath for primary veins
                if depth == 0 and s < steps - 2:
                    nx = -math.sin(curr_angle) * 0.0022
                    ny = math.cos(curr_angle) * 0.0022
                    vertices.extend([curr_x + nx, curr_y + ny, act_0, seg_int * 0.65, seed + 0.13])
                    vertices.extend([next_x + nx, next_y + ny, act_1, seg_int * 0.65, seed + 0.13])

                if s % 3 == 0:
                    self.emitter_points.append((next_x, next_y, act_1))

                # Recursive branching into smaller sub-veins and fractured circuits
                if depth < 3 and s > 2 and rng.random() < (0.34 - depth * 0.08):
                    branch_sign = -1.0 if rng.random() < 0.5 else 1.0
                    branch_angle = curr_angle + branch_sign * rng.uniform(0.38, 0.92)
                    grow_branch(
                        next_x,
                        next_y,
                        branch_angle,
                        length * rng.uniform(0.42, 0.68),
                        depth + 1,
                        act_1,
                        seg_int * 0.85,
                        rng.random(),
                    )

                curr_x, curr_y = next_x, next_y

        for i in range(num_roots):
            base_angle = (i / float(num_roots)) * math.tau + rng.uniform(-0.08, 0.08)
            start_r = eye_r * rng.uniform(0.94, 1.04)
            sx = math.cos(base_angle) * start_r
            sy = math.sin(base_angle) * start_r
            # Staggered activation thresholds so corruption spreads progressively
            act_start = (i % 7) * 0.085 + rng.uniform(0.0, 0.12)
            total_len = rng.uniform(0.55, 1.35) * 1.12
            grow_branch(sx, sy, base_angle, total_len, 0, act_start, rng.uniform(0.75, 1.0), rng.random())

        return np.array(vertices, dtype=np.float32)

    def initialize(self):
        self.shaders.build_program(
            "corruption",
            CORRUPTION_VERTEX_SHADER,
            CORRUPTION_FRAGMENT_SHADER,
        )
        data = self._build_tendril_geometry()
        self.vertex_count = len(data) // 5

        self.vao = glGenVertexArrays(1)
        glBindVertexArray(self.vao)

        self.vbo = glGenBuffers(1)
        glBindBuffer(GL_ARRAY_BUFFER, self.vbo)
        glBufferData(GL_ARRAY_BUFFER, data.nbytes, data, GL_STATIC_DRAW)

        stride = 5 * 4
        glVertexAttribPointer(0, 2, GL_FLOAT, GL_FALSE, stride, ctypes.c_void_p(0))
        glEnableVertexAttribArray(0)
        glVertexAttribPointer(1, 1, GL_FLOAT, GL_FALSE, stride, ctypes.c_void_p(8))
        glEnableVertexAttribArray(1)
        glVertexAttribPointer(2, 1, GL_FLOAT, GL_FALSE, stride, ctypes.c_void_p(12))
        glEnableVertexAttribArray(2)
        glVertexAttribPointer(3, 1, GL_FLOAT, GL_FALSE, stride, ctypes.c_void_p(16))
        glEnableVertexAttribArray(3)

        glBindBuffer(GL_ARRAY_BUFFER, 0)
        glBindVertexArray(0)

    def render(self, aspect, anim):
        if self.vertex_count == 0 or anim.corruption_level <= 0.005:
            return

        glEnable(GL_BLEND)
        glBlendFunc(GL_SRC_ALPHA, GL_ONE)
        glLineWidth(1.0)

        self.shaders.use("corruption")
        self.shaders.set_1f("corruption", "uCorruption", anim.corruption_level)
        self.shaders.set_1f("corruption", "uTime", anim.elapsed)
        self.shaders.set_1f("corruption", "uAspect", aspect)

        glBindVertexArray(self.vao)
        glDrawArrays(GL_LINES, 0, self.vertex_count)
        glBindVertexArray(0)

        glBlendFunc(GL_SRC_ALPHA, GL_ONE_MINUS_SRC_ALPHA)

    def cleanup(self):
        if self.vbo is not None:
            glDeleteBuffers(1, [self.vbo])
            self.vbo = None
        if self.vao is not None:
            glDeleteVertexArrays(1, [self.vao])
            self.vao = None


class ParticleSystem:
    """GPU-rendered digital fragment & corrupted spark particle buffer."""

    def __init__(self, shader_manager, max_particles=420):
        self.shaders = shader_manager
        self.max_particles = max_particles
        self.vao = None
        self.vbo = None

        # Preallocated NumPy arrays to avoid frame-by-frame heap churn
        self.pos = np.zeros((max_particles, 2), dtype=np.float32)
        self.vel = np.zeros((max_particles, 2), dtype=np.float32)
        self.life = np.zeros(max_particles, dtype=np.float32)
        self.max_life = np.ones(max_particles, dtype=np.float32)
        self.size = np.zeros(max_particles, dtype=np.float32)
        self.ptype = np.zeros(max_particles, dtype=np.float32)
        self.gpu_buffer = np.zeros((max_particles, 5), dtype=np.float32)
        self.gpu_dirty = True

    def _respawn(self, idx, emitters, corruption):
        if emitters and corruption > 0.08 and random.random() < 0.72:
            valid = [e for e in emitters if e[2] <= corruption + 0.08]
            if valid:
                ex, ey, _ = random.choice(valid)
                self.pos[idx, 0] = ex + random.uniform(-0.02, 0.02)
                self.pos[idx, 1] = ey + random.uniform(-0.02, 0.02)
                angle = math.atan2(ey, ex) + random.uniform(-0.9, 0.9)
                speed = random.uniform(0.04, 0.22)
                self.vel[idx, 0] = math.cos(angle) * speed
                self.vel[idx, 1] = math.sin(angle) * speed
            else:
                angle = random.uniform(0.0, math.tau)
                r = random.uniform(0.32, 0.42)
                self.pos[idx, 0] = math.cos(angle) * r
                self.pos[idx, 1] = math.sin(angle) * r
                self.vel[idx, 0] = math.cos(angle) * random.uniform(0.03, 0.14)
                self.vel[idx, 1] = math.sin(angle) * random.uniform(0.03, 0.14)
        else:
            angle = random.uniform(0.0, math.tau)
            r = random.uniform(0.28, 0.95)
            self.pos[idx, 0] = math.cos(angle) * r
            self.pos[idx, 1] = math.sin(angle) * r
            self.vel[idx, 0] = random.uniform(-0.04, 0.04)
            self.vel[idx, 1] = random.uniform(0.01, 0.08)

        self.max_life[idx] = random.uniform(1.1, 3.4)
        self.life[idx] = self.max_life[idx]
        self.size[idx] = random.uniform(2.0, 5.8)
        self.ptype[idx] = random.random()

    def initialize(self, emitters):
        self.shaders.build_program(
            "particles",
            PARTICLE_VERTEX_SHADER,
            PARTICLE_FRAGMENT_SHADER,
        )
        for i in range(self.max_particles):
            self._respawn(i, emitters, 0.35)
            self.life[i] *= random.random()

        # Populate the CPU staging buffer before the first GPU allocation.
        self._pack_gpu_buffer()
        self.gpu_dirty = False

        self.vao = glGenVertexArrays(1)
        glBindVertexArray(self.vao)

        self.vbo = glGenBuffers(1)
        glBindBuffer(GL_ARRAY_BUFFER, self.vbo)
        glBufferData(GL_ARRAY_BUFFER, self.gpu_buffer.nbytes, self.gpu_buffer, GL_DYNAMIC_DRAW)

        stride = 5 * 4
        glVertexAttribPointer(0, 2, GL_FLOAT, GL_FALSE, stride, ctypes.c_void_p(0))
        glEnableVertexAttribArray(0)
        glVertexAttribPointer(1, 1, GL_FLOAT, GL_FALSE, stride, ctypes.c_void_p(8))
        glEnableVertexAttribArray(1)
        glVertexAttribPointer(2, 1, GL_FLOAT, GL_FALSE, stride, ctypes.c_void_p(12))
        glEnableVertexAttribArray(2)
        glVertexAttribPointer(3, 1, GL_FLOAT, GL_FALSE, stride, ctypes.c_void_p(16))
        glEnableVertexAttribArray(3)

        glBindBuffer(GL_ARRAY_BUFFER, 0)
        glBindVertexArray(0)

    def update(self, dt, emitters, corruption):
        self.life -= dt
        self.pos += self.vel * dt
        # Subtle turbulence
        self.vel[:, 0] += np.sin(self.pos[:, 1] * 12.0) * 0.03 * dt
        self.vel[:, 1] += np.cos(self.pos[:, 0] * 12.0) * 0.03 * dt

        dead = np.where(self.life <= 0.0)[0]
        for idx in dead:
            self._respawn(int(idx), emitters, corruption)

        self._pack_gpu_buffer()
        self.gpu_dirty = True

    def _pack_gpu_buffer(self):
        norm_life = np.clip(self.life / self.max_life, 0.0, 1.0)
        alpha = np.sin(norm_life * math.pi) * 0.85

        self.gpu_buffer[:, 0:2] = self.pos
        self.gpu_buffer[:, 2] = self.size
        self.gpu_buffer[:, 3] = alpha
        self.gpu_buffer[:, 4] = self.ptype

    def render(self, aspect, anim):
        # paintGL() owns the current OpenGL context; upload staged CPU data here.
        if self.gpu_dirty:
            glBindBuffer(GL_ARRAY_BUFFER, self.vbo)
            glBufferSubData(GL_ARRAY_BUFFER, 0, self.gpu_buffer.nbytes, self.gpu_buffer)
            glBindBuffer(GL_ARRAY_BUFFER, 0)
            self.gpu_dirty = False

        glEnable(GL_BLEND)
        glEnable(GL_PROGRAM_POINT_SIZE)
        glBlendFunc(GL_SRC_ALPHA, GL_ONE)

        self.shaders.use("particles")
        self.shaders.set_1f("particles", "uAspect", aspect)
        self.shaders.set_1f("particles", "uCorruption", anim.corruption_level)
        self.shaders.set_1f("particles", "uTime", anim.elapsed)

        glBindVertexArray(self.vao)
        glDrawArrays(GL_POINTS, 0, self.max_particles)
        glBindVertexArray(0)

        glDisable(GL_PROGRAM_POINT_SIZE)
        glBlendFunc(GL_SRC_ALPHA, GL_ONE_MINUS_SRC_ALPHA)

    def cleanup(self):
        if self.vbo is not None:
            glDeleteBuffers(1, [self.vbo])
            self.vbo = None
        if self.vao is not None:
            glDeleteVertexArrays(1, [self.vao])
            self.vao = None


OVERLAY_FRAGMENT_SHADER = """
#version 330 core
in vec2 vUv;
out vec4 FragColor;
uniform sampler2D uOverlay;
void main() {
    FragColor = texture(uOverlay, vUv);
}
"""


class HUD:
    """Renderizador OpenGL do HUD Corrompido, adaptado ao loop principal Pygame."""

    def __init__(self, tela):
        if not OPENGL_DISPONIVEL:
            raise RuntimeError(
                "O HUD Corrompido precisa do PyOpenGL. Instale com: pip install PyOpenGL PyOpenGL_accelerate\n"
                f"Detalhe: {OPENGL_ERRO_IMPORT}"
            )

        self.tela = tela
        self.anim = AnimationController()
        self.diag = SystemDiagnostics()
        self.shaders = ShaderManager()
        self.eye_renderer = EyeRenderer(self.shaders)
        self.corruption_engine = CorruptionEngine(self.shaders)
        self.particle_system = ParticleSystem(self.shaders, max_particles=420)

        self.fbo = None
        self.fbo_tex = None
        self.fbo_width = 0
        self.fbo_height = 0
        self.post_vao = None
        self.post_vbo = None
        self.overlay_texture = None
        self.gl_ready = False
        self.gl_error_message = ""

        self.glow = True
        self.fps = 60
        # Mantidos para compatibilidade com os handlers do loop original do Jarvis.
        self.scroll_jarvis = 0
        self.scroll_usuario = 0
        self.last_state = "AGUARDANDO"
        self.font_title = pygame.font.SysFont("consolas", 15, bold=True)
        self.font_sub = pygame.font.SysFont("consolas", 8)
        self.font_core = pygame.font.SysFont("consolas", 9, bold=True)
        self.font_clock = pygame.font.SysFont("consolas", 13, bold=True)
        self.font_bottom = pygame.font.SysFont("consolas", 9, bold=True)
        self.font_button = pygame.font.SysFont("consolas", 9, bold=True)
        # Tipografia maior e de alto contraste para o campo de digitação.
        self.font_input = pygame.font.SysFont("consolas", 17)
        self.font_input_label = pygame.font.SysFont("consolas", 10, bold=True)
        self.font_input_hint = pygame.font.SysFont("consolas", 9)
        self.overlay = pygame.Surface((LARGURA, ALTURA), pygame.SRCALPHA, 32)

        self._initialize_gl()

    def _create_fullscreen_quad(self):
        quad_data = np.array(
            [
                -1.0, -1.0, 0.0, 0.0,
                 1.0, -1.0, 1.0, 0.0,
                 1.0,  1.0, 1.0, 1.0,
                -1.0, -1.0, 0.0, 0.0,
                 1.0,  1.0, 1.0, 1.0,
                -1.0,  1.0, 0.0, 1.0,
            ], dtype=np.float32
        )
        self.post_vao = glGenVertexArrays(1)
        glBindVertexArray(self.post_vao)
        self.post_vbo = glGenBuffers(1)
        glBindBuffer(GL_ARRAY_BUFFER, self.post_vbo)
        glBufferData(GL_ARRAY_BUFFER, quad_data.nbytes, quad_data, GL_STATIC_DRAW)
        stride = 4 * 4
        glVertexAttribPointer(0, 2, GL_FLOAT, GL_FALSE, stride, ctypes.c_void_p(0))
        glEnableVertexAttribArray(0)
        glVertexAttribPointer(1, 2, GL_FLOAT, GL_FALSE, stride, ctypes.c_void_p(8))
        glEnableVertexAttribArray(1)
        glBindBuffer(GL_ARRAY_BUFFER, 0)
        glBindVertexArray(0)

    def _rebuild_fbo(self, width, height):
        width, height = max(1, int(width)), max(1, int(height))
        if self.fbo is not None and width == self.fbo_width and height == self.fbo_height:
            return

        if self.fbo is not None:
            glDeleteFramebuffers(1, [self.fbo])
            self.fbo = None
        if self.fbo_tex is not None:
            glDeleteTextures(1, [self.fbo_tex])
            self.fbo_tex = None

        self.fbo_tex = glGenTextures(1)
        glBindTexture(GL_TEXTURE_2D, self.fbo_tex)
        glTexImage2D(GL_TEXTURE_2D, 0, GL_RGBA16F, width, height, 0, GL_RGBA, GL_FLOAT, None)
        glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MIN_FILTER, GL_LINEAR)
        glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MAG_FILTER, GL_LINEAR)
        glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_WRAP_S, GL_CLAMP_TO_EDGE)
        glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_WRAP_T, GL_CLAMP_TO_EDGE)
        self.fbo = glGenFramebuffers(1)
        glBindFramebuffer(GL_FRAMEBUFFER, self.fbo)
        glFramebufferTexture2D(GL_FRAMEBUFFER, GL_COLOR_ATTACHMENT0, GL_TEXTURE_2D, self.fbo_tex, 0)
        status = glCheckFramebufferStatus(GL_FRAMEBUFFER)
        if status != GL_FRAMEBUFFER_COMPLETE:
            # Fallback para GPUs/drivers sem FBO float renderizável.
            glDeleteFramebuffers(1, [self.fbo])
            glDeleteTextures(1, [self.fbo_tex])
            self.fbo_tex = glGenTextures(1)
            glBindTexture(GL_TEXTURE_2D, self.fbo_tex)
            glTexImage2D(GL_TEXTURE_2D, 0, GL_RGBA8, width, height, 0, GL_RGBA, GL_UNSIGNED_BYTE, None)
            glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MIN_FILTER, GL_LINEAR)
            glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MAG_FILTER, GL_LINEAR)
            glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_WRAP_S, GL_CLAMP_TO_EDGE)
            glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_WRAP_T, GL_CLAMP_TO_EDGE)
            self.fbo = glGenFramebuffers(1)
            glBindFramebuffer(GL_FRAMEBUFFER, self.fbo)
            glFramebufferTexture2D(GL_FRAMEBUFFER, GL_COLOR_ATTACHMENT0, GL_TEXTURE_2D, self.fbo_tex, 0)
            status = glCheckFramebufferStatus(GL_FRAMEBUFFER)
            if status != GL_FRAMEBUFFER_COMPLETE:
                glBindFramebuffer(GL_FRAMEBUFFER, 0)
                raise RuntimeError(f"Framebuffer OpenGL incompleto: 0x{status:X}")

        glBindFramebuffer(GL_FRAMEBUFFER, 0)
        glBindTexture(GL_TEXTURE_2D, 0)
        self.fbo_width, self.fbo_height = width, height

    def _initialize_gl(self):
        version = glGetString(GL_VERSION)
        if not version:
            raise RuntimeError("Não foi possível criar um contexto OpenGL. Atualize o driver da GPU.")
        version_text = version.decode("ascii", errors="replace") if isinstance(version, bytes) else str(version)
        print(f"[JARVIS] OpenGL: {version_text}")

        glDisable(GL_DEPTH_TEST)
        glEnable(GL_BLEND)
        glBlendFunc(GL_SRC_ALPHA, GL_ONE_MINUS_SRC_ALPHA)

        self.eye_renderer.initialize()
        self.corruption_engine.initialize()
        self.particle_system.initialize(self.corruption_engine.emitter_points)
        self.shaders.build_program("postprocess", FULLSCREEN_VERTEX_SHADER, POSTPROCESS_FRAGMENT_SHADER)
        self.shaders.build_program("overlay", FULLSCREEN_VERTEX_SHADER, OVERLAY_FRAGMENT_SHADER)
        self._create_fullscreen_quad()

        self.overlay_texture = glGenTextures(1)
        glBindTexture(GL_TEXTURE_2D, self.overlay_texture)
        glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MIN_FILTER, GL_LINEAR)
        glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MAG_FILTER, GL_LINEAR)
        glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_WRAP_S, GL_CLAMP_TO_EDGE)
        glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_WRAP_T, GL_CLAMP_TO_EDGE)
        glBindTexture(GL_TEXTURE_2D, 0)

        w, h = pygame.display.get_window_size()
        self._rebuild_fbo(w, h)
        glViewport(0, 0, w, h)
        self.gl_ready = True

    def register_message_corruption(self):
        """Avança a infecção a cada mensagem real enviada ou recebida."""
        global NIVEL_CORRUPCAO_IA
        self.anim.bump_corruption(1.0)
        NIVEL_CORRUPCAO_IA = self.anim.target_corruption

    def toggle_corruption(self):
        self.anim.toggle_corruption()

    def reset_corruption(self):
        global NIVEL_CORRUPCAO_IA
        self.anim.reset_corruption()
        NIVEL_CORRUPCAO_IA = 0.0

    def set_mode(self, mode):
        global NIVEL_CORRUPCAO_IA
        self.anim.set_mode(mode)
        NIVEL_CORRUPCAO_IA = self.anim.target_corruption

    def set_cursor(self, pos):
        w, h = pygame.display.get_window_size()
        nx = (float(pos[0]) / max(1, w)) * 2.0 - 1.0
        ny = 1.0 - (float(pos[1]) / max(1, h)) * 2.0
        self.anim.set_cursor_normalized(nx, ny)

    def atualizar(self, dt, estado):
        self.last_state = estado
        self.anim.update(dt)
        self.diag.update(self.anim)
        self.particle_system.update(
            self.anim.dt,
            self.corruption_engine.emitter_points,
            self.anim.corruption_level,
        )

    def _draw_glass_panel(self, surf, rect, corruption, pulse):
        panel = pygame.Surface((rect.w, rect.h), pygame.SRCALPHA, 32)
        pygame.draw.rect(panel, (14, 15, 18, 166), panel.get_rect(), border_radius=9)
        pygame.draw.rect(panel, (115, 118, 124, 160), panel.get_rect(), 1, border_radius=9)
        # Reflexo diagonal e microtextura do vidro fumê original.
        for y in range(5, rect.h, 6):
            pygame.draw.line(panel, (255, 255, 255, 6), (3, y), (rect.w - 3, y), 1)
        accent = misturar((20, 165, 245), (245, 42, 48), corruption)
        sheen = (*accent, int(12 + 22 * corruption))
        pygame.draw.line(panel, sheen, (12, 2), (int(rect.w * .84), rect.h - 2), 2)
        border = (*accent, int(75 + 95 * corruption + 20 * pulse))
        pygame.draw.rect(panel, border, panel.get_rect(), 2, border_radius=9)
        pygame.draw.rect(panel, (170, 174, 180, 195), panel.get_rect(), 1, border_radius=9)
        # Brackets técnicos que migram de azul para vermelho.
        b = 15
        c = (*accent, int(145 + 100 * corruption))
        pygame.draw.line(panel, c, (0, rect.h - b), (0, rect.h), 2)
        pygame.draw.line(panel, c, (0, rect.h - 1), (b, rect.h - 1), 2)
        pygame.draw.line(panel, c, (rect.w - b, 0), (rect.w, 0), 2)
        pygame.draw.line(panel, c, (rect.w - 1, 0), (rect.w - 1, b), 2)
        surf.blit(panel, rect.topleft)

    def _wrap_input_lines(self, text, max_width):
        """Quebra o texto digitado por largura real da fonte, preservando linhas manuais."""
        if not text:
            return [""]
        result = []
        for paragraph in str(text).split("\n"):
            words = paragraph.split(" ")
            line = ""
            for word in words:
                candidate = word if not line else line + " " + word
                if self.font_input.size(candidate)[0] <= max_width:
                    line = candidate
                    continue
                if line:
                    result.append(line)
                    line = ""
                # Evita que palavras/URLs muito longas escapem do campo.
                chunk = ""
                for char in word:
                    if chunk and self.font_input.size(chunk + char)[0] > max_width:
                        result.append(chunk)
                        chunk = char
                    else:
                        chunk += char
                line = chunk
            result.append(line)
        return result or [""]

    def _draw_text_entry(self, surf, text):
        """Campo de texto dedicado: legível, opaco e sem esconder o núcleo do olho."""
        w, h = LARGURA, ALTURA
        margin = max(18, int(w * 0.015))
        bottom_h = max(56, int(h * 0.072))
        bottom_y = h - bottom_h - int(margin * 0.72)
        panel_w = min(int(w * 0.80), w - margin * 2)
        panel_h = max(94, int(h * 0.135))
        panel_x = (w - panel_w) // 2
        panel_y = max(80, bottom_y - panel_h - 12)
        panel_rect = pygame.Rect(panel_x, panel_y, panel_w, panel_h)

        accent = misturar((35, 178, 255), (255, 55, 64), self.anim.corruption_level)
        # Fundo quase opaco para o texto nunca se perder sobre as animações do olho.
        pygame.draw.rect(surf, (3, 9, 17, 246), panel_rect, border_radius=10)
        pygame.draw.rect(surf, (10, 23, 37, 250), panel_rect.inflate(-4, -4), border_radius=8)
        pygame.draw.rect(surf, (*accent, 235), panel_rect, 2, border_radius=10)
        pygame.draw.line(surf, (*accent, 110),
                         (panel_x + 14, panel_y + 28),
                         (panel_rect.right - 14, panel_y + 28), 1)

        label = self.font_input_label.render("TEXT TRANSMISSION // INPUT BUFFER", True,
                                             (105, 205, 255) if self.anim.corruption_level < 0.5 else (255, 115, 120))
        surf.blit(label, (panel_x + 16, panel_y + 9))
        count = self.font_input_hint.render(f"{len(text)}/4000", True, (155, 174, 192))
        surf.blit(count, (panel_rect.right - count.get_width() - 16, panel_y + 9))

        text_left = panel_x + 17
        text_top = panel_y + 39
        text_bottom = panel_rect.bottom - 20
        max_text_width = panel_w - 36
        line_height = self.font_input.get_linesize() + 2
        max_lines = max(1, (text_bottom - text_top) // line_height)
        lines = self._wrap_input_lines(text, max_text_width)
        visible = lines[-max_lines:]
        if not text:
            placeholder = self.font_input.render("Digite sua mensagem aqui...", True, (133, 158, 181))
            surf.blit(placeholder, (text_left, text_top))
        else:
            for idx, line in enumerate(visible):
                rendered = self.font_input.render(line, True, (239, 246, 255))
                surf.blit(rendered, (text_left, text_top + idx * line_height))

        # Cursor brilhante no fim do último trecho visível.
        if int(self.anim.elapsed * 2.2) % 2 == 0:
            last_line = visible[-1] if visible else ""
            cursor_x = text_left + self.font_input.size(last_line)[0] + 2
            cursor_y = text_top + max(0, len(visible) - 1) * line_height + 1
            cursor_x = min(cursor_x, panel_rect.right - 16)
            pygame.draw.line(surf, (*accent, 255),
                             (cursor_x, cursor_y), (cursor_x, cursor_y + self.font_input.get_height() - 3), 2)

        hint = self.font_input_hint.render("ENTER  ENVIAR     ESC  CANCELAR", True, (147, 169, 190))
        surf.blit(hint, (panel_rect.right - hint.get_width() - 16, panel_rect.bottom - 15 - hint.get_height()))

    def _draw_overlay(self, texto_usuario="", texto_jarvis=""):
        surf = self.overlay
        surf.fill((0, 0, 0, 0))
        w, h = LARGURA, ALTURA
        c = self.anim.corruption_level
        accent = misturar((24, 178, 250), (248, 48, 48), c)
        margin = max(18, int(w * .015))
        top_h = max(56, int(h * .072))
        bot_h = max(56, int(h * .072))
        top = pygame.Rect(margin, int(margin * .72), w - margin * 2, top_h)
        bottom = pygame.Rect(margin, h - bot_h - int(margin * .72), w - margin * 2, bot_h)
        self._draw_glass_panel(surf, top, c, self.anim.pulse)
        self._draw_glass_panel(surf, bottom, c, self.anim.pulse)

        # Identidade à esquerda.
        title = self.font_title.render("J.A.R.V.I.S.", True, (235, 238, 242))
        surf.blit(title, (top.x + 20, top.y + 6))
        subtitle = self.font_sub.render("JUST A RATHER VERY INTELLIGENT SYSTEM", True, (195, 200, 206))
        surf.blit(subtitle, (top.x + 21, top.y + 34))

        # Core ID e modo no centro.
        modes = {
            1: "MODE 01 // OBSERVATION",
            2: "MODE 02 // DEEP DIAGNOSTICS",
            3: "MODE 03 // CRITICAL OVERRIDE",
        }
        mode_txt = modes.get(self.anim.mode, modes[1])
        core = self.font_core.render("CORE ID: MARK-VII // NEURAL MATRIX v13.4", True, accent)
        mode = self.font_core.render(f"{mode_txt}   |   GRID: {'ON' if self.anim.grid_enabled else 'OFF'}", True, (210, 214, 220))
        surf.blit(core, core.get_rect(center=(w // 2, top.y + 17)))
        surf.blit(mode, mode.get_rect(center=(w // 2, top.y + 39)))

        # Relógio e link no canto direito.
        now = datetime.now().strftime("%H:%M:%S.%f")[:-4]
        clock = self.font_clock.render(now, True, (235, 238, 242))
        surf.blit(clock, (top.right - clock.get_width() - 20, top.y + 6))
        integrity = self.diag.metrics["SYSTEM INTEGRITY"]
        conn = "LINK COMPROMISED" if c > .55 else ("LINK UNSTABLE" if c > .25 else "LINK ENCRYPTED")
        status = self.font_sub.render(f"{conn}  //  INTEGRITY {integrity:05.1f}%", True,
                                      accent if c > .02 else (70, 185, 240))
        surf.blit(status, (top.right - status.get_width() - 20, top.y + 36))
        beacon_x, beacon_y = top.right - 355, top.y + 42
        pygame.draw.circle(surf, (*accent, 150), (beacon_x, beacon_y), 7)
        pygame.draw.circle(surf, (*accent, 255), (beacon_x, beacon_y), 3)

        # Faixa inferior com telemetria e controles para continuar usando o Jarvis.
        left = self.font_bottom.render("NEURAL CORE // MARK-VII", True, (185, 190, 198))
        mid = self.font_bottom.render(f"CORRUPTION LEVEL  {c * 100:05.1f}%", True, accent)
        fps = self.font_bottom.render(f"{self.fps:02d} FPS", True, (145, 151, 160))
        surf.blit(left, (bottom.x + 18, bottom.y + 23))
        surf.blit(mid, mid.get_rect(center=(w // 2, bottom.y + 29)))
        surf.blit(fps, (bottom.right - 420, bottom.y + 23))

        y_btn = bottom.y + 14
        rect_voz = pygame.Rect(bottom.right - 330, y_btn, 88, 29)
        rect_txt = pygame.Rect(bottom.right - 234, y_btn, 88, 29)
        rect_copy = pygame.Rect(bottom.right - 138, y_btn, 112, 29)
        for rect, label, hot in (
            (rect_voz, "F1  VOICE", MODO_ENTRADA == "VOZ"),
            (rect_txt, "F2  TEXT", MODO_ENTRADA == "TEXTO"),
            (rect_copy, "COPY", False),
        ):
            col = accent if hot or c > 0.02 else (40, 150, 205)
            pygame.draw.rect(surf, (17, 12, 16, 190), rect, border_radius=4)
            pygame.draw.rect(surf, (*col, 225), rect, 1, border_radius=4)
            label_img = self.font_button.render(label, True, (230, 220, 222))
            surf.blit(label_img, label_img.get_rect(center=rect.center))

        # F2 abre um campo real de digitação, separado da telemetria inferior.
        # O texto é desenhado em fonte grande e sobre um fundo escuro quase opaco.
        if MODO_ENTRADA == "TEXTO":
            self._draw_text_entry(surf, texto_usuario or "")

        return rect_voz, rect_txt, rect_copy

    def _upload_overlay(self, surface):
        if surface.get_size() != (LARGURA, ALTURA):
            surface = pygame.transform.smoothscale(surface, (LARGURA, ALTURA))
        raw = pygame.image.tostring(surface, "RGBA", True)
        glActiveTexture(GL_TEXTURE0)
        glBindTexture(GL_TEXTURE_2D, self.overlay_texture)
        glPixelStorei(GL_UNPACK_ALIGNMENT, 1)
        glTexImage2D(GL_TEXTURE_2D, 0, GL_RGBA, LARGURA, ALTURA, 0, GL_RGBA, GL_UNSIGNED_BYTE, raw)
        self.shaders.use("overlay")
        self.shaders.set_1i("overlay", "uOverlay", 0)
        glBindVertexArray(self.post_vao)
        glDrawArrays(GL_TRIANGLES, 0, 6)
        glBindVertexArray(0)
        glBindTexture(GL_TEXTURE_2D, 0)
        glUseProgram(0)

    def _window_size(self):
        try:
            w, h = pygame.display.get_window_size()
        except Exception:
            w, h = LARGURA, ALTURA
        return max(1, int(w)), max(1, int(h))

    def desenhar(self, estado, texto_usuario, texto_jarvis):
        if not self.gl_ready:
            raise RuntimeError("O renderizador OpenGL do HUD não foi inicializado.")
        w, h = self._window_size()
        if w != self.fbo_width or h != self.fbo_height:
            self._rebuild_fbo(w, h)
        aspect = w / float(h)

        # PASSO 1 — Olho biomecânico e geometria real do HUD original.
        glBindFramebuffer(GL_FRAMEBUFFER, self.fbo)
        glViewport(0, 0, w, h)
        glClearColor(0.01, 0.01, 0.014, 1.0)
        glClear(GL_COLOR_BUFFER_BIT | GL_DEPTH_BUFFER_BIT)
        self.eye_renderer.render(w, h, self.anim)
        self.corruption_engine.render(aspect, self.anim)
        self.particle_system.render(aspect, self.anim)

        # PASSO 2 — Bloom, aberração cromática, scanlines, glitch e vinheta.
        glBindFramebuffer(GL_FRAMEBUFFER, 0)
        glViewport(0, 0, w, h)
        glDisable(GL_BLEND)
        self.shaders.use("postprocess")
        glActiveTexture(GL_TEXTURE0)
        glBindTexture(GL_TEXTURE_2D, self.fbo_tex)
        self.shaders.set_1i("postprocess", "uSceneTex", 0)
        self.shaders.set_2f("postprocess", "uResolution", w, h)
        self.shaders.set_1f("postprocess", "uTime", self.anim.elapsed)
        self.shaders.set_1f("postprocess", "uCorruption", self.anim.corruption_level)
        self.shaders.set_1f("postprocess", "uGlitch", self.anim.glitch_spike)
        self.shaders.set_1i("postprocess", "uQuality", 1 if self.glow else 0)
        glBindVertexArray(self.post_vao)
        glDrawArrays(GL_TRIANGLES, 0, 6)
        glBindVertexArray(0)
        glBindTexture(GL_TEXTURE_2D, 0)
        glUseProgram(0)

        # PASSO 3 — Barras de vidro fumê do HUD original + botões Pygame.
        rects = self._draw_overlay(texto_usuario, texto_jarvis)
        glEnable(GL_BLEND)
        glBlendFunc(GL_SRC_ALPHA, GL_ONE_MINUS_SRC_ALPHA)
        self._upload_overlay(self.overlay)
        glDisable(GL_BLEND)
        return rects

    def present_surface(self, surface):
        """Mostra o chat Pygame na mesma janela OpenGL, sem abrir uma janela extra."""
        w, h = self._window_size()
        glBindFramebuffer(GL_FRAMEBUFFER, 0)
        glViewport(0, 0, w, h)
        glDisable(GL_BLEND)
        glClearColor(0.015, 0.018, 0.025, 1.0)
        glClear(GL_COLOR_BUFFER_BIT | GL_DEPTH_BUFFER_BIT)
        self._upload_overlay(surface)

    def cleanup(self):
        if not self.gl_ready:
            return
        self.eye_renderer.cleanup()
        self.corruption_engine.cleanup()
        self.particle_system.cleanup()
        if self.post_vbo is not None:
            glDeleteBuffers(1, [self.post_vbo])
        if self.post_vao is not None:
            glDeleteVertexArrays(1, [self.post_vao])
        if self.fbo is not None:
            glDeleteFramebuffers(1, [self.fbo])
        if self.fbo_tex is not None:
            glDeleteTextures(1, [self.fbo_tex])
        if self.overlay_texture is not None:
            glDeleteTextures(1, [self.overlay_texture])
        self.shaders.cleanup()
        self.gl_ready = False

class RenderedMessage:
    """
    Pré-calcula a altura e as linhas de uma mensagem para evitar
    reprocessar a cada frame.
    """
    def __init__(self, role, content, timestamp, fonts, bubble_max_w):
        self.role      = role
        self.content   = content
        self.timestamp = timestamp
        self.fonts     = fonts
        self.bmax      = bubble_max_w
        self._lines    = None
        self._height   = None
        self.copy_btn  = None
        self.code_copy_btns = []

    def _build(self):
        """Parseia markdown e quebra em linhas, calcula altura total."""
        f_body   = self.fonts['body']
        f_bold   = self.fonts['bold']
        f_code   = self.fonts['code']
        f_small  = self.fonts['small']
        f_h1     = self.fonts['h1']
        f_h2     = self.fonts['h2']
        f_h3     = self.fonts['h3']

        pad_x  = 14
        inner_w = self.bmax - pad_x * 2

        segs = _parse_markdown(self.content)
        lines = []

        for seg in segs:
            t  = seg['type']
            ct = seg['content']

            if t == 'code_block':

                raw_lines = ct.split('\n')
                lines.append({'kind': 'code_start', 'lang': seg.get('lang',''), 'raw': ct})
                for rl in raw_lines:
                    lines.append({'kind': 'code_line', 'text': rl, 'font': f_code,
                                  'color': (160, 220, 180), 'indent': 0, 'extra_top': 0})
                lines.append({'kind': 'code_end'})

            elif t == 'code_inline':
                wrapped = _wrap_text(ct, f_code, inner_w - 8)
                for li, wl in enumerate(wrapped):
                    lines.append({'kind': 'code_inline', 'text': wl, 'font': f_code,
                                  'color': (140, 200, 160), 'indent': 0,
                                  'extra_top': 4 if li == 0 else 0})

            elif t == 'bold':
                wrapped = _wrap_text(ct, f_bold, inner_w)
                for wl in wrapped:
                    lines.append({'kind': 'text', 'text': wl, 'font': f_bold,
                                  'color': C_WHITE, 'indent': 0, 'extra_top': 0})

            elif t == 'h1':
                wrapped = _wrap_text(ct, f_h1, inner_w)
                for li, wl in enumerate(wrapped):
                    lines.append({'kind': 'text', 'text': wl, 'font': f_h1,
                                  'color': C_CYAN, 'indent': 0, 'extra_top': 10 if li == 0 else 0})

            elif t == 'h2':
                wrapped = _wrap_text(ct, f_h2, inner_w)
                for li, wl in enumerate(wrapped):
                    lines.append({'kind': 'text', 'text': wl, 'font': f_h2,
                                  'color': C_CYAN, 'indent': 0, 'extra_top': 8 if li == 0 else 0})

            elif t == 'h3':
                wrapped = _wrap_text(ct, f_h3, inner_w)
                for li, wl in enumerate(wrapped):
                    lines.append({'kind': 'text', 'text': wl, 'font': f_h3,
                                  'color': _lerp_col(C_CYAN, C_WHITE, 0.5),
                                  'indent': 0, 'extra_top': 6 if li == 0 else 0})

            elif t == 'bullet':
                wrapped = _wrap_text(ct, f_body, inner_w - 16)
                for li, wl in enumerate(wrapped):
                    lines.append({'kind': 'bullet', 'text': wl, 'font': f_body,
                                  'color': C_WHITE, 'indent': 16, 'extra_top': 2 if li == 0 else 0})

            elif t == 'numbered':
                wrapped = _wrap_text(ct, f_body, inner_w - 16)
                for li, wl in enumerate(wrapped):
                    lines.append({'kind': 'numbered', 'text': wl, 'font': f_body,
                                  'color': C_WHITE, 'indent': 16, 'extra_top': 2 if li == 0 else 0})

            else:
                if ct == '':
                    lines.append({'kind': 'blank', 'extra_top': 4})
                    continue
                wrapped = _wrap_text(ct, f_body, inner_w)
                for wl in wrapped:
                    lines.append({'kind': 'text', 'text': wl, 'font': f_body,
                                  'color': C_WHITE, 'indent': 0, 'extra_top': 0})

        self._lines = lines

        h = pad_x
        in_code = False
        for ln in lines:
            k = ln.get('kind', 'text')
            if k == 'code_start':
                in_code = True
                h += 24
            elif k == 'code_end':
                in_code = False
                h += 8
            elif k == 'blank':
                h += ln.get('extra_top', 4)
            elif k in ('text', 'bold', 'code_inline', 'bullet', 'numbered', 'code_line'):
                font = ln['font']
                h += ln.get('extra_top', 0) + font.get_linesize() + 2
            elif k in ('h1', 'h2', 'h3'):
                font = ln['font']
                h += ln.get('extra_top', 0) + font.get_linesize() + 4

        h += f_small.get_linesize() + 10 + pad_x
        self._height = max(h, 44)

    @property
    def height(self):
        if self._height is None:
            self._build()
        return self._height

    @property
    def lines(self):
        if self._lines is None:
            self._build()
        return self._lines

    def invalidate(self):
        """Chama quando o conteúdo for atualizado (streaming)."""
        self._lines  = None
        self._height = None

class Conversa:
    def __init__(self, titulo="Nova conversa", historico_global=None):
        self.id      = str(int(time.time() * 1000))
        self.titulo  = titulo

        self.msgs_globais = historico_global
        self.mensagens_render: list[RenderedMessage] = []
        self.criada_em = datetime.now()

    def to_dict(self):
        return {
            'id':      self.id,
            'titulo':  self.titulo,
            'criada':  self.criada_em.isoformat(),
            'msgs':    self.msgs_globais or [],
        }

    @staticmethod
    def from_dict(data, fonts, bubble_max_w):
        c = Conversa(titulo=data.get('titulo', 'Conversa'))
        c.id       = data.get('id', c.id)
        c.criada_em = datetime.fromisoformat(data.get('criada', datetime.now().isoformat()))
        c.msgs_globais = data.get('msgs', [])

        for m in c.msgs_globais:
            role    = m.get('role', 'user')
            content = m.get('content', '')
            if role not in ('user', 'assistant'):
                continue
            rm = RenderedMessage(role, content, datetime.now(), fonts, bubble_max_w)
            c.mensagens_render.append(rm)
        return c

W, H = 1280, 720

C_BG        = (  4,   8,  18)
C_PANEL     = (  8,  14,  28)
C_BORDER    = ( 20,  45,  65)
C_CYAN      = (  0, 210, 190)
C_CYAN_DIM  = (  0, 100,  90)
C_PURPLE    = (110,  70, 220)
C_PURPLE_DIM= ( 50,  30, 100)
C_WHITE     = (220, 232, 245)
C_MUTED     = ( 80, 105, 130)
C_USER_BG   = ( 12,  22,  42)
C_BOT_BG    = (  6,  14,  26)
C_INPUT_BG  = (  6,  12,  24)
C_ERR       = (220,  60,  60)
C_OK        = (  0, 200, 120)
C_WARN      = (220, 160,  40)
C_CODE_BG   = (  8,  16,  30)
C_CODE_BORDER=(22,  52,  72)

SIDEBAR_W   = 256
HEADER_H    =  60
INPUT_H     = 104
MSG_PAD_X   =  18
MSG_PAD_Y   =  10
BUBBLE_MAX_W= 640
CODE_FONT_SZ=  14

SCROLL_SPEED = 48

def _lerp(a, b, t):
    return a + (b - a) * max(0.0, min(1.0, t))

def _lerp_col(c1, c2, t):
    return tuple(int(_lerp(c1[i], c2[i], t)) for i in range(3))

def _esc(col, k):
    k = max(0.0, min(1.0, k))
    return (int(col[0]*k), int(col[1]*k), int(col[2]*k))

def _alpha(col, a):
    """Retorna (R,G,B,A) com alpha 0–255."""
    return (*col, int(a))

def _draw_rect_alpha(surf, col_rgb, alpha, rect, border_radius=0):
    """Desenha retângulo semitransparente usando Surface temporária."""
    tmp = pygame.Surface((rect.width, rect.height), pygame.SRCALPHA)
    if border_radius > 0:
        pygame.draw.rect(tmp, (*col_rgb, alpha), tmp.get_rect(), border_radius=border_radius)
    else:
        tmp.fill((*col_rgb, alpha))
    surf.blit(tmp, rect.topleft)

draw_rect_alpha = _draw_rect_alpha


def _rounded_rect(surf, col, rect, r=8, width=0):
    pygame.draw.rect(surf, col, rect, width, border_radius=r)

def _corner_marks(surf, col, rect, size=16, width=2):
    """Marcas de canto estilo HUD futurista."""
    x, y, w, h = rect.x, rect.y, rect.width, rect.height
    pairs = [
        ((x, y+size), (x, y), (x+size, y)),
        ((x+w-size, y), (x+w, y), (x+w, y+size)),
        ((x, y+h-size), (x, y+h), (x+size, y+h)),
        ((x+w-size, y+h), (x+w, y+h), (x+w, y+h-size)),
    ]
    for p1, p2, p3 in pairs:
        pygame.draw.line(surf, col, p1, p2, width)
        pygame.draw.line(surf, col, p2, p3, width)

def _glow_line(surf, col, p1, p2, width=1, blur_steps=3):
    """Linha com glow suave por sobreposição."""
    for i in range(blur_steps, 0, -1):
        c = _esc(col, 0.15 * i / blur_steps)
        pygame.draw.line(surf, c, p1, p2, width + i * 2)
    pygame.draw.line(surf, col, p1, p2, width)

def _wrap_text(text, font, max_width):
    """Quebra texto em linhas respeitando max_width em pixels."""
    words = text.split(' ')
    lines = []
    current = ''
    for word in words:
        test = (current + ' ' + word).strip()
        if font.size(test)[0] <= max_width or not current:
            current = test
        else:
            lines.append(current)
            current = word
    if current:
        lines.append(current)
    return lines or ['']

def _parse_markdown(text):
    """
    Divide o texto em segmentos tipados:
    {'type': 'text'|'bold'|'code_inline'|'code_block', 'content': str, 'lang': str}
    """
    segments = []

    parts = re.split(r'```(\w*)\n?(.*?)```', text, flags=re.DOTALL)
    i = 0
    while i < len(parts):
        chunk = parts[i]
        if chunk:

            sub = re.split(r'(\*\*.*?\*\*|`[^`]+`)', chunk)
            for s in sub:
                if s.startswith('**') and s.endswith('**'):
                    segments.append({'type': 'bold', 'content': s[2:-2]})
                elif s.startswith('`') and s.endswith('`'):
                    segments.append({'type': 'code_inline', 'content': s[1:-1]})
                elif s:

                    for line in s.split('\n'):
                        if line.startswith('### '):
                            segments.append({'type': 'h3', 'content': line[4:]})
                        elif line.startswith('## '):
                            segments.append({'type': 'h2', 'content': line[3:]})
                        elif line.startswith('# '):
                            segments.append({'type': 'h1', 'content': line[2:]})
                        elif line.startswith('- ') or line.startswith('* '):
                            segments.append({'type': 'bullet', 'content': line[2:]})
                        elif re.match(r'^\d+\. ', line):
                            segments.append({'type': 'numbered', 'content': re.sub(r'^\d+\. ', '', line)})
                        else:
                            if line or segments:
                                segments.append({'type': 'text', 'content': line})
        i += 1
        if i < len(parts):
            lang = parts[i] if i < len(parts) else ''
            i += 1
            code = parts[i] if i < len(parts) else ''
            segments.append({'type': 'code_block', 'content': code.rstrip(), 'lang': lang})
            i += 1
    return segments

class ThinkingDots:
    def __init__(self):
        self.t = 0.0

    def update(self, dt):
        self.t += dt

    def draw(self, surf, cx, cy, col=C_CYAN, r=4, spacing=14):
        """Três pontos pulsando em ondas."""
        for i in range(3):
            fase = self.t * 3.0 + i * 0.8
            scale = 0.5 + 0.5 * math.sin(fase)
            ri = max(1, int(r * (0.6 + 0.4 * scale)))
            alpha_v = int(80 + 175 * scale)
            px = cx + (i - 1) * spacing
            tmp = pygame.Surface((ri*2+2, ri*2+2), pygame.SRCALPHA)
            pygame.draw.circle(tmp, (*col, alpha_v), (ri+1, ri+1), ri)
            surf.blit(tmp, (px - ri - 1, cy - ri - 1))

class ScanLine:
    def __init__(self, width):
        self.x   = 0.0
        self.w   = width
        self.vel = width * 0.4

    def update(self, dt):
        self.x += self.vel * dt
        if self.x > self.w + 60:
            self.x = -60

    def draw(self, surf, y, h, col=C_CYAN):
        x = int(self.x)
        for ox, alpha in [(-20, 0), (-8, 40), (0, 110), (8, 40), (20, 0)]:
            xi = x + ox
            if 0 <= xi < self.w:
                tmp = pygame.Surface((2, h), pygame.SRCALPHA)
                tmp.fill((*col, alpha))
                surf.blit(tmp, (xi, y))

class ChatJarvis:
    """
    Interface de chat completa do Jarvis.

    Parâmetros
    ----------
    tela            : pygame.Surface principal (1280×720)
    historico_global: lista de dicts {'role', 'content'} compartilhada com o resto do Jarvis
    fn_processar    : função processar_requisicao(modo, texto, falar_resposta=False)
    fn_processando  : callable que retorna bool — True se a IA estiver ocupada
    """
    CONV_FILE = "conversas_chat.json"

    def __init__(self, tela, historico_global, fn_processar, fn_processando,
                 fn_salvar=None, fn_corrupcao=None):
        self.tela            = tela
        self.historico       = historico_global
        self.fn_processar    = fn_processar
        self.fn_processando  = fn_processando
        self.fn_salvar       = fn_salvar
        self.fn_corrupcao    = fn_corrupcao
        self.corruption_level = 0.0
        self.corruption_segments = []

        self._init_fonts()
        self._init_surfaces()
        self._init_state()
        self._init_animacoes()
        self._carregar_conversas()
        self._build_corruption_paths()

    def set_corruption_level(self, level):
        self.corruption_level = max(0.0, min(1.0, float(level)))

    def _register_corruption_event(self):
        if self.fn_corrupcao:
            try:
                self.fn_corrupcao()
            except Exception as erro:
                print(f"[JARVIS] Não foi possível atualizar a corrupção visual: {erro}")

    def _build_corruption_paths(self):
        """Cria veias determinísticas que avançam das bordas para as mensagens."""
        rng = random.Random(713)
        self.corruption_segments = []

        roots = [
            (SIDEBAR_W + 5, HEADER_H + 55, 0.08, 0.22, 0.0),
            (W - 8, HEADER_H + 85, math.pi, 0.23, 0.08),
            (W - 8, H - INPUT_H - 32, math.pi * 0.88, 0.21, 0.12),
            (SIDEBAR_W + 12, H - INPUT_H - 8, -0.18, 0.22, 0.05),
            (int(W * 0.57), HEADER_H + 3, math.pi / 2, 0.18, 0.14),
        ]

        def grow(x, y, angle, length, depth, activation_start, seed):
            steps = 11 if depth == 0 else (8 if depth == 1 else 6)
            step_len = length / steps
            px, py, direction = float(x), float(y), angle
            for i in range(steps):
                direction += rng.uniform(-0.32, 0.32)
                # Inclina suavemente os ramos para dentro da área de conversa.
                tx, ty = W * 0.55, H * 0.52
                desired = math.atan2(ty - py, tx - px)
                delta = math.atan2(math.sin(desired - direction), math.cos(desired - direction))
                direction += delta * (0.10 if depth == 0 else 0.06)
                nx = px + math.cos(direction) * step_len
                ny = py + math.sin(direction) * step_len
                reveal = min(0.98, activation_start + 0.012 + (i + 1) / steps * 0.56)
                self.corruption_segments.append((px, py, nx, ny, reveal, depth, seed))

                # Ramificações laterais aparecem depois que o tronco chega nelas.
                if depth < 2 and i in (3, 7) and rng.random() < 0.82:
                    side = -1 if rng.random() < 0.5 else 1
                    grow(nx, ny, direction + side * rng.uniform(0.58, 0.95),
                         length * rng.uniform(0.36, 0.52), depth + 1,
                         min(0.94, reveal + 0.06), rng.random())
                px, py = nx, ny

        for index, (x, y, angle, length_factor, start) in enumerate(roots):
            grow(x, y, angle, W * length_factor * 1.9, 0, start, rng.random())

    def _draw_corruption_overlay(self, surf):
        """Mostra a corrupção nas molduras e margens, sem cobrir o texto."""
        level = max(0.0, min(1.0, self.corruption_level))
        if level <= 0.008:
            return

        accent = _lerp_col((25, 185, 245), (255, 48, 58), level)
        pulse = 0.5 + 0.5 * math.sin(self.t * (5.0 + 7.0 * level))
        alpha = int(45 + 125 * level + 20 * pulse)

        # Moldura externa contaminada: os efeitos ficam fora da área de leitura.
        pygame.draw.rect(surf, (*accent, alpha), pygame.Rect(1, 1, W - 2, H - 2), 1)
        pygame.draw.line(surf, (*accent, min(230, alpha + 25)),
                         (SIDEBAR_W - 1, 0), (SIDEBAR_W - 1, H), 1)
        pygame.draw.line(surf, (*accent, min(230, alpha + 25)),
                         (SIDEBAR_W, HEADER_H - 1), (W, HEADER_H - 1), 1)
        pygame.draw.line(surf, (*accent, min(230, alpha + 25)),
                         (SIDEBAR_W, H - INPUT_H), (W, H - INPUT_H), 1)

        # Veias de corrupção limitadas às bordas do painel, nunca sobre os textos.
        edge = 19
        old_clip = surf.get_clip()
        edge_rects = (
            pygame.Rect(0, 0, W, 7),
            pygame.Rect(0, H - 8, W, 8),
            pygame.Rect(0, 0, 7, H),
            pygame.Rect(W - 8, 0, 8, H),
            pygame.Rect(SIDEBAR_W, HEADER_H, edge, H - HEADER_H - INPUT_H),
            pygame.Rect(W - edge, HEADER_H, edge, H - HEADER_H - INPUT_H),
        )
        for clip_rect in edge_rects:
            surf.set_clip(clip_rect)
            for x1, y1, x2, y2, activation, depth, seed in self.corruption_segments:
                if level < activation:
                    continue
                progress = min(1.0, (level - activation) / 0.13)
                line_alpha = int((22 + 100 * level) * (0.45 + 0.55 * progress))
                width = 1 if depth else (2 if level > 0.55 else 1)
                pygame.draw.line(surf, (255, 34, 45, max(14, line_alpha // 2)),
                                 (int(x1), int(y1)), (int(x2), int(y2)), width + 2)
                pygame.draw.line(surf, (255, 55, 65, line_alpha),
                                 (int(x1), int(y1)), (int(x2), int(y2)), width)
            surf.set_clip(old_clip)

        # Interferências curtas somente no cabeçalho/rodapé e trilho lateral.
        if level > 0.16:
            rng = random.Random(int(self.t * (13 + level * 18)) + 271)
            for _ in range(1 + int(level * 12)):
                y = rng.choice((rng.randrange(2, HEADER_H - 2),
                                rng.randrange(H - INPUT_H + 2, H - 2)))
                x = rng.randrange(SIDEBAR_W + 4, W - 12)
                width = rng.randrange(8, int(18 + 85 * level))
                pygame.draw.line(surf, (255, 42, 52, int(35 + 90 * level)),
                                 (x, y), (min(W - 2, x + width), y), 1)

        # Telemetria discreta no canto inferior da barra lateral.
        label = self.fonts['status'].render(
            f"CORRUPTION // {int(level * 100):02d}%", True, accent)
        label.set_alpha(min(255, 125 + int(110 * level)))
        surf.blit(label, (12, H - 69))

    def _init_fonts(self):
        """Tipografia técnica consistente com o HUD principal."""
        def _f(size, bold=False):
            return pygame.font.SysFont('consolas,couriernew,monospace', size, bold=bold)

        self.fonts = {
            'title': _f(22, True),
            'h1': _f(21, True),
            'h2': _f(18, True),
            'h3': _f(16, True),
            'body': _f(16),
            'bold': _f(16, True),
            'small': _f(11),
            'code': _f(max(13, CODE_FONT_SZ)),
            'label': _f(11, True),
            'sidebar': _f(12),
            'sidebar_bold': _f(12, True),
            'input': _f(16),
            'placeholder': _f(15),
            'status': _f(10, True),
        }

    def _init_surfaces(self):
        self.surf_main    = pygame.Surface((W, H), pygame.SRCALPHA)
        self.surf_sidebar = pygame.Surface((SIDEBAR_W, H))
        self.surf_msg     = pygame.Surface((W - SIDEBAR_W, H - HEADER_H - INPUT_H), pygame.SRCALPHA)
        self.surf_input   = pygame.Surface((W - SIDEBAR_W, INPUT_H), pygame.SRCALPHA)
        self.surf_header  = pygame.Surface((W - SIDEBAR_W, HEADER_H), pygame.SRCALPHA)

        self.msg_area = pygame.Rect(SIDEBAR_W, HEADER_H, W - SIDEBAR_W, H - HEADER_H - INPUT_H)
        self.BUBBLE_MAX_W = min(BUBBLE_MAX_W, self.msg_area.width - MSG_PAD_X * 2)

    def _init_state(self):

        self.scroll_y       = 0
        self.scroll_target  = 0
        self.auto_scroll    = True
        self.total_msg_h    = 0

        self.input_text     = ''
        self.input_focused  = True
        self.cursor_pos     = 0
        self.input_lines    = ['']

        self.search_mode    = False
        self.search_text    = ''
        self.search_hits    = []
        self.search_cur     = 0

        self.editing_last   = False

        self.modal          = None

        self.hover_msg_idx  = -1
        self.hover_btn      = None
        self.hover_conv_idx = -1

        self.sidebar_rename_idx = -1
        self.rename_text        = ''

        self.conv_idx = 0

        self.copy_flash     = {}

        self._completed = deque()
        self._request_pending = False

    def _init_animacoes(self):
        self.t            = 0.0
        self.dt           = 0.0
        self.thinking     = ThinkingDots()
        self.scanline     = ScanLine(W - SIDEBAR_W)
        self.scroll_vel   = 0.0
        self.status_pulse = 0.0
        self.last_msg_count = 0

    def _carregar_conversas(self):
        """Carrega histórico de conversas salvas do disco."""
        import json
        self.conversas: list[Conversa] = []
        if os.path.exists(self.CONV_FILE):
            try:
                with open(self.CONV_FILE, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                for d in data:
                    c = Conversa.from_dict(d, self.fonts, self.BUBBLE_MAX_W)
                    self.conversas.append(c)
            except Exception:
                pass

        conv_atual = Conversa(titulo="Conversa atual", historico_global=self.historico)

        for m in self.historico:
            role    = m.get('role', '')
            content = m.get('content', '')
            if role not in ('user', 'assistant') or not content.strip():
                continue
            rm = RenderedMessage(role, content, datetime.now(), self.fonts, self.BUBBLE_MAX_W)
            conv_atual.mensagens_render.append(rm)
        self.conversas.insert(0, conv_atual)
        self.conv_idx = 0
        self._recalc_total_height()
        self._snap_to_bottom()

    def _salvar_conversas(self):
        """Salva conversas arquivadas; a ativa permanece em memoria.json."""
        import json
        data = [c.to_dict() for c in self.conversas[1:]]
        temporario = self.CONV_FILE + '.tmp'
        try:
            with open(temporario, 'w', encoding='utf-8') as f:
                json.dump(data, f, ensure_ascii=False, indent=2)
            os.replace(temporario, self.CONV_FILE)
        except Exception as erro:
            print(f'[CHAT] Não foi possível salvar conversas: {erro}')
            try:
                if os.path.exists(temporario):
                    os.remove(temporario)
            except OSError:
                pass

    @property
    def conv(self) -> Conversa:
        return self.conversas[self.conv_idx]

    @property
    def mensagens(self) -> list:
        return self.conv.mensagens_render

    def _recalc_total_height(self):
        h = MSG_PAD_Y
        for rm in self.mensagens:
            h += rm.height + MSG_PAD_Y
        self.total_msg_h = h

    def _snap_to_bottom(self):
        vis_h = self.msg_area.height
        self.scroll_target = max(0, self.total_msg_h - vis_h)
        self.scroll_y      = self.scroll_target

    def _clamp_scroll(self):
        vis_h = self.msg_area.height
        max_s = max(0, self.total_msg_h - vis_h)
        self.scroll_target = max(0, min(self.scroll_target, max_s))

    def _esta_processando(self):
        return self._request_pending or bool(self.fn_processando())

    def _add_message(self, role, content):
        """Adiciona uma mensagem à camada visual da conversa ativa."""
        rm = RenderedMessage(role, content, datetime.now(), self.fonts, self.BUBBLE_MAX_W)
        self.mensagens.append(rm)

        self._recalc_total_height()
        if self.auto_scroll:
            self._snap_to_bottom()

    def _send_message(self, text):
        text = text.strip()
        if not text or self._esta_processando():
            return

        self._request_pending = True
        self._add_message('user', text)
        self._register_corruption_event()
        if self.conv.titulo in ('Nova conversa', 'Conversa atual'):
            self.conv.titulo = text.replace('\n', ' ')[:30].strip() or 'Nova conversa'
            if len(text) > 30:
                self.conv.titulo = self.conv.titulo.rstrip() + '…'

        rm_bot = RenderedMessage('assistant', '...', datetime.now(), self.fonts, self.BUBBLE_MAX_W)
        self.mensagens.append(rm_bot)
        self._recalc_total_height()
        if self.auto_scroll:
            self._snap_to_bottom()

        def _worker():
            try:
                resultado = self.fn_processar('TEXTO', text, falar_resposta=False)
                resposta = str(resultado).strip() if resultado else ''
                if not resposta:
                    for item in reversed(self.historico):
                        if item.get('role') == 'assistant':
                            resposta = str(item.get('content', '')).strip()
                            break
                if not resposta:
                    resposta = '[Sem resposta do Jarvis]'
            except Exception as erro:
                resposta = f'Erro no chat: {erro}'
            self._completed.append((rm_bot, resposta, None))

        threading.Thread(target=_worker, daemon=True, name='JarvisChatWorker').start()

    def _send_voice(self):
        """Entrada de voz dentro do chat; a transcrição também aparece na conversa."""
        if self._esta_processando():
            return
        self._request_pending = True
        placeholder = RenderedMessage('assistant', '...', datetime.now(), self.fonts, self.BUBBLE_MAX_W)
        self.mensagens.append(placeholder)
        self._recalc_total_height()
        if self.auto_scroll:
            self._snap_to_bottom()
        inicio = len(self.historico)

        def _worker():
            try:
                resultado = self.fn_processar('VOZ', '', falar_resposta=False)
                novos = self.historico[inicio:] if inicio <= len(self.historico) else []
                texto_usuario = ''
                if isinstance(resultado, dict):
                    texto_usuario = str(resultado.get('user', '')).strip()
                    resposta = str(resultado.get('assistant', '')).strip()
                else:
                    texto_usuario = next((str(m.get('content', '')) for m in novos if m.get('role') == 'user'), '')
                    resposta = str(resultado).strip() if resultado else ''
                if not resposta:
                    resposta = next((str(m.get('content', '')) for m in reversed(novos) if m.get('role') == 'assistant'), '')
                if not resposta:
                    resposta = '[Não consegui concluir a solicitação por voz]'
            except Exception as erro:
                texto_usuario, resposta = '', f'Erro no reconhecimento de voz: {erro}'
            self._completed.append((placeholder, resposta, texto_usuario or None))

        threading.Thread(target=_worker, daemon=True, name='JarvisVoiceChatWorker').start()

    @staticmethod
    def _snapshot_conversa(conversa):
        """Preserva toda a conversa visível, não só a janela curta de contexto da IA."""
        renderizadas = [
            {"role": m.role, "content": m.content}
            for m in conversa.mensagens_render
            if m.role in ("user", "assistant") and isinstance(m.content, str) and m.content.strip()
        ]
        return renderizadas if renderizadas else list(conversa.msgs_globais or [])

    def _nova_conversa(self):
        """Salva a atual e cria nova conversa com histórico limpo."""
        import json
        if self.conv_idx == 0 and self.mensagens:

            copia = Conversa(titulo=self.conv.titulo or "Conversa arquivada")
            copia.msgs_globais = self._snapshot_conversa(self.conv)
            for m in copia.msgs_globais:
                role, content = m.get('role',''), m.get('content','')
                if role not in ('user','assistant') or not content.strip():
                    continue
                rm = RenderedMessage(role, content, datetime.now(), self.fonts, self.BUBBLE_MAX_W)
                copia.mensagens_render.append(rm)
            self.conversas.insert(1, copia)

        self.historico.clear()
        nova = Conversa(titulo="Nova conversa", historico_global=self.historico)
        self.conversas[0] = nova
        self.conv_idx = 0
        self._recalc_total_height()
        self._snap_to_bottom()
        if self.fn_salvar:
            self.fn_salvar()
        self._salvar_conversas()

    def _abrir_conversa(self, idx):
        if self._esta_processando() or not 0 <= idx < len(self.conversas):
            return
        if idx == self.conv_idx:
            return

        ativa = self.conversas[self.conv_idx]
        ativa.msgs_globais = self._snapshot_conversa(ativa)
        selecionada = self.conversas.pop(idx)
        contexto = list(selecionada.msgs_globais or [])
        self.conversas.insert(0, selecionada)
        self.historico[:] = contexto
        selecionada.msgs_globais = self.historico
        self.conv_idx = 0
        if self.fn_salvar:
            self.fn_salvar()
        self._recalc_total_height()
        self._snap_to_bottom()
        self.modal = None
        self._salvar_conversas()

    def _deletar_conversa(self, idx):
        if self._esta_processando():
            return
        if not 0 <= idx < len(self.conversas):
            return
        removida = self.conversas.pop(idx)
        if idx == 0:
            self.historico.clear()
            if self.conversas:
                proxima = self.conversas.pop(0)
                self.conversas.insert(0, proxima)
                self.historico.extend(proxima.msgs_globais or [])
                proxima.msgs_globais = self.historico
            else:
                self.conversas.insert(0, Conversa(titulo='Nova conversa', historico_global=self.historico))
            self.conv_idx = 0
            if self.fn_salvar:
                self.fn_salvar()
        self._salvar_conversas()
        self._recalc_total_height()
        self._snap_to_bottom()

    def _confirmar_delete(self, idx):
        self.modal = {
            'tipo':   'confirm_delete',
            'idx':    idx,
            'titulo': 'Excluir conversa?',
            'msg':    f'"{self.conversas[idx].titulo}" será removida.',
            'btn_ok': 'Excluir',
            'btn_cancel': 'Cancelar',
        }

    def _run_search(self):
        q = self.search_text.lower()
        self.search_hits = [i for i, rm in enumerate(self.mensagens)
                            if q and q in rm.content.lower()]
        self.search_cur = len(self.search_hits) - 1

    def _search_jump(self):
        if not self.search_hits:
            return
        idx = self.search_hits[self.search_cur]

        y = MSG_PAD_Y
        for i, rm in enumerate(self.mensagens):
            if i == idx:
                self.scroll_target = max(0, y - 60)
                self.auto_scroll   = False
                break
            y += rm.height + MSG_PAD_Y

    def processar_evento(self, ev):
        """
        Processa um pygame.event.
        Retorna 'fechar' se o chat deve ser fechado, None caso contrário.
        """
        mpos = pygame.mouse.get_pos()

        if self.modal:
            return self._processar_modal(ev)

        if ev.type == pygame.KEYDOWN:
            return self._handle_keydown(ev)

        if ev.type == pygame.TEXTINPUT:
            self._handle_textinput(ev)

        if ev.type == pygame.MOUSEBUTTONDOWN:
            return self._handle_mousedown(ev, mpos)

        if ev.type == pygame.MOUSEWHEEL:
            self._handle_scroll(ev, mpos)

        if ev.type == pygame.MOUSEMOTION:
            self._handle_hover(mpos)

        return None

    def _processar_modal(self, ev):
        if ev.type != pygame.MOUSEBUTTONDOWN:
            if ev.type == pygame.KEYDOWN and ev.key == pygame.K_ESCAPE:
                self.modal = None
            return None
        mx, my = ev.pos
        tipo = self.modal.get('tipo')
        if tipo == 'confirm_delete':
            ok_r  = self._modal_btn_rect('ok')
            can_r = self._modal_btn_rect('cancel')
            if ok_r.collidepoint(mx, my):
                self._deletar_conversa(self.modal['idx'])
                self.modal = None
            elif can_r.collidepoint(mx, my):
                self.modal = None
        return None

    def _modal_btn_rect(self, which):
        mx, my = W//2, H//2
        mw, mh = 420, 180
        bw, bh = 130, 36
        y = my - mh//2 + mh - bh - 20
        if which == 'ok':
            return pygame.Rect(mx - bw - 10, y, bw, bh)
        return pygame.Rect(mx + 10, y, bw, bh)

    def _handle_keydown(self, ev):
        k = ev.key
        mods = pygame.key.get_mods()

        if self.sidebar_rename_idx >= 0:
            if k == pygame.K_ESCAPE:
                self.sidebar_rename_idx = -1
                self.rename_text = ''
            elif k == pygame.K_BACKSPACE:
                self.rename_text = self.rename_text[:-1]
            elif k == pygame.K_RETURN:
                titulo = self.rename_text.strip()
                if titulo and 0 <= self.sidebar_rename_idx < len(self.conversas):
                    self.conversas[self.sidebar_rename_idx].titulo = titulo[:60]
                    self._salvar_conversas()
                self.sidebar_rename_idx = -1
                self.rename_text = ''
            return None

        if k == pygame.K_F2 and self.hover_conv_idx >= 0:
            self.sidebar_rename_idx = self.hover_conv_idx
            self.rename_text = self.conversas[self.hover_conv_idx].titulo
            return None

        if k in (pygame.K_F3, pygame.K_ESCAPE):
            if self.search_mode:
                self.search_mode = False
                self.search_text = ''
                return None
            return 'fechar'

        if k == pygame.K_f and (mods & pygame.KMOD_CTRL):
            self.search_mode = not self.search_mode
            if not self.search_mode:
                self.search_text = ''
                self.search_hits = []
            return None

        if self.search_mode:
            if k == pygame.K_BACKSPACE:
                self.search_text = self.search_text[:-1]
                self._run_search()
            elif k == pygame.K_RETURN:
                if self.search_hits:
                    self.search_cur = (self.search_cur - 1) % len(self.search_hits)
                    self._search_jump()
            return None

        if k == pygame.K_BACKSPACE:
            if self.input_text:
                self.input_text = self.input_text[:-1]
        elif k == pygame.K_RETURN:
            if mods & pygame.KMOD_SHIFT:
                self.input_text += '\n'
            else:
                self._send_message(self.input_text)
                self.input_text = ''
        elif k == pygame.K_n and (mods & pygame.KMOD_CTRL):
            if not self._esta_processando():
                self._nova_conversa()
        elif k == pygame.K_l and (mods & pygame.KMOD_CTRL):
            if not self._esta_processando():
                self._confirmar_delete(0)
        elif k == pygame.K_END:
            self.auto_scroll = True
            self._snap_to_bottom()
        elif k == pygame.K_HOME:
            self.auto_scroll   = False
            self.scroll_target = 0

        return None

    def _handle_textinput(self, ev):
        if self.sidebar_rename_idx >= 0:
            if len(self.rename_text) < 60:
                self.rename_text += ev.text
        elif self.search_mode:
            self.search_text += ev.text
            self._run_search()
        elif self.input_focused:
            if len(self.input_text) < 4000:
                self.input_text += ev.text

    def _handle_mousedown(self, ev, mpos):
        mx, my = mpos
        btn = ev.button

        if mx < SIDEBAR_W:
            self._handle_sidebar_click(mx, my, btn)
            return None

        if my >= H - INPUT_H:
            self.input_focused = True

            send_r = self._send_btn_rect()
            if send_r.collidepoint(mx, my):
                self._send_message(self.input_text)
                self.input_text = ''
            return None

        rel_y = my - self.msg_area.y + self.scroll_y
        y_cur = MSG_PAD_Y
        for i, rm in enumerate(self.mensagens):
            msg_top = y_cur
            msg_bot = y_cur + rm.height
            if msg_top <= rel_y <= msg_bot:
                bubble_x = (self.msg_area.right - self.BUBBLE_MAX_W - MSG_PAD_X
                            if rm.role == 'user' else self.msg_area.x + MSG_PAD_X)
                bubble_y = self.msg_area.y - self.scroll_y + y_cur
                if rm.copy_btn:
                    abs_btn = rm.copy_btn.move(bubble_x, bubble_y)
                    if abs_btn.collidepoint(mx, my):
                        self._copy_to_clipboard(rm.content, f'msg_{i}')
                for code_idx, (code_btn, code_text) in enumerate(rm.code_copy_btns):
                    abs_code_btn = code_btn.move(bubble_x, bubble_y)
                    if abs_code_btn.collidepoint(mx, my):
                        self._copy_to_clipboard(code_text, f'code_{i}_{code_idx}')
            y_cur += rm.height + MSG_PAD_Y

        self.input_focused = False
        return None

    def _handle_sidebar_click(self, mx, my, btn):
        if self._esta_processando():
            return

        nova_r = self._sidebar_nova_btn_rect()
        if nova_r.collidepoint(mx, my):
            self._nova_conversa()
            return

        for i, (r_nome, r_del) in enumerate(self._sidebar_conv_rects()):
            if r_nome.collidepoint(mx, my):
                if btn == 1:
                    self._abrir_conversa(i)
                elif btn == 3:
                    self.sidebar_rename_idx = i
                    self.rename_text = self.conversas[i].titulo
                return
            if r_del and r_del.collidepoint(mx, my):
                self._confirmar_delete(i)
                return

    def _handle_scroll(self, ev, mpos):
        mx, my = mpos
        if mx >= SIDEBAR_W and HEADER_H <= my < H - INPUT_H:
            delta = ev.y * SCROLL_SPEED
            self.scroll_target -= delta
            self._clamp_scroll()

            if delta > 0:
                self.auto_scroll = False

            vis_h = self.msg_area.height
            max_s = max(0, self.total_msg_h - vis_h)
            if self.scroll_target >= max_s - 2:
                self.auto_scroll = True

    def _handle_hover(self, mpos):
        mx, my = mpos
        self.hover_btn = None

        self.hover_conv_idx = -1
        if mx < SIDEBAR_W:
            for i, (r_nome, _) in enumerate(self._sidebar_conv_rects()):
                if r_nome.collidepoint(mx, my):
                    self.hover_conv_idx = i
                    break

    def _send_btn_rect(self):
        bw, bh = 90, 36
        x = W - bw - 16
        y = H - INPUT_H + (INPUT_H - bh) // 2
        return pygame.Rect(x, y, bw, bh)

    def _sidebar_nova_btn_rect(self):
        return pygame.Rect(12, 68, SIDEBAR_W - 24, 32)

    def _sidebar_conv_rects(self):
        """Retorna lista de (rect_nome, rect_delete) para cada conversa."""
        rects = []
        y = 118
        for i, c in enumerate(self.conversas):
            r_nome = pygame.Rect(8, y, SIDEBAR_W - 44, 36)
            r_del  = pygame.Rect(SIDEBAR_W - 36, y + 8, 20, 20)
            rects.append((r_nome, r_del))
            y += 40
            if y > H - 60:
                break
        return rects

    def _copy_to_clipboard(self, text, key):
        try:
            pygame.scrap.put(pygame.SCRAP_TEXT, text.encode('utf-8'))
        except Exception:
            pass
        self.copy_flash[key] = 1.5

    def atualizar(self, dt):
        self.dt  = dt
        self.t  += dt
        self.thinking.update(dt)
        self.scanline.update(dt)
        self.status_pulse += dt * 2.5

        while self._completed:
            rm_bot, resposta, texto_usuario = self._completed.popleft()
            if texto_usuario:
                owner = next((c for c in self.conversas if rm_bot in c.mensagens_render), self.conv)
                mensagem_usuario = RenderedMessage('user', texto_usuario, datetime.now(), self.fonts, self.BUBBLE_MAX_W)
                try:
                    pos = owner.mensagens_render.index(rm_bot)
                    owner.mensagens_render.insert(pos, mensagem_usuario)
                except ValueError:
                    owner.mensagens_render.append(mensagem_usuario)
                # A mensagem do usuário já foi contabilizada em _send_message().
            rm_bot.content = resposta
            self._register_corruption_event()
            rm_bot.invalidate()
            self._request_pending = False
            self._recalc_total_height()
            if self.auto_scroll:
                self._snap_to_bottom()
            self._salvar_conversas()

        diff = self.scroll_target - self.scroll_y
        if abs(diff) > 0.5:
            self.scroll_y += diff * min(1.0, dt * 14)
        else:
            self.scroll_y = self.scroll_target
        self.scroll_y = max(0, self.scroll_y)

        n = len(self.mensagens)
        if n != self.last_msg_count:
            self.last_msg_count = n
            self._recalc_total_height()
            if self.auto_scroll:
                self._snap_to_bottom()

        for k in list(self.copy_flash.keys()):
            self.copy_flash[k] -= dt
            if self.copy_flash[k] <= 0:
                del self.copy_flash[k]

    def desenhar(self):
        """
        Desenha a interface completa sobre self.tela.
        Retorna 'fechar' se o usuário acionou o botão de fechar, None caso contrário.
        """
        tela = self.tela

        tela.fill(C_BG)

        self._draw_sidebar(tela)

        self._draw_header(tela)

        self._draw_messages(tela)

        self._draw_scrollbar(tela)

        self._draw_input(tela)

        if self.search_mode:
            self._draw_search_bar(tela)

        if self.modal:
            self._draw_modal(tela)

        self._draw_corruption_overlay(tela)
        return None

    def _draw_sidebar(self, surf):
        """Barra lateral como módulo de navegação holográfico."""
        level = self.corruption_level
        accent = _lerp_col(C_CYAN, (255, 54, 62), level)
        sb = pygame.Rect(0, 0, SIDEBAR_W, H)
        side_bg = _lerp_col((5, 11, 21), (17, 5, 12), level * 0.72)
        side_head_bg = _lerp_col((7, 18, 31), (24, 6, 13), level * 0.76)
        pygame.draw.rect(surf, side_bg, sb)
        pygame.draw.rect(surf, side_head_bg, pygame.Rect(0, 0, SIDEBAR_W, 112))
        pygame.draw.line(surf, (21, 48, 67), (SIDEBAR_W - 1, 0),
                         (SIDEBAR_W - 1, H), 1)
        pygame.draw.line(surf, (*accent, 220), (0, 1), (SIDEBAR_W - 1, 1), 2)
        pygame.draw.line(surf, (*_esc(accent, 0.22), 150), (13, 58),
                         (SIDEBAR_W - 13, 58), 1)

        # Linhas de grade muito suaves, atrás dos controles.
        for gy in range(118, H - 52, 24):
            pygame.draw.line(surf, (9, 22, 34), (8, gy), (SIDEBAR_W - 8, gy), 1)

        f_title = self.fonts['title']
        title = f_title.render('J.A.R.V.I.S.', True, accent)
        surf.blit(title, (15, 13))
        sub = self.fonts['status'].render('NEURAL COMMUNICATION CORE', True,
                                           (123, 157, 181))
        surf.blit(sub, (16, 41))
        pygame.draw.circle(surf, (35, 225, 170), (SIDEBAR_W - 20, 25), 3)
        online = self.fonts['status'].render('LINK READY', True, (100, 193, 166))
        surf.blit(online, (SIDEBAR_W - online.get_width() - 15, 34))

        # Botão existente: preserva exatamente o retângulo usado pelo mouse.
        nova_r = self._sidebar_nova_btn_rect()
        is_hov = nova_r.collidepoint(pygame.mouse.get_pos())
        _draw_rect_alpha(surf, (7, 29, 43), 235, nova_r, border_radius=4)
        border = accent if is_hov else _lerp_col((25, 105, 135), accent, 0.48)
        pygame.draw.rect(surf, (*border, 230 if is_hov else 150), nova_r, 1, border_radius=4)
        _corner_marks(surf, border, nova_r, size=8, width=1)
        btn_txt = self.fonts['sidebar_bold'].render('+  NEW SESSION   [CTRL+N]', True,
                                                     (177, 225, 239) if is_hov else (120, 171, 193))
        surf.blit(btn_txt, btn_txt.get_rect(center=nova_r.center))

        # Rótulo da lista de sessões.
        sec = self.fonts['status'].render(
            f'SESSION ARCHIVE  //  {len(self.conversas):02d}', True, (82, 133, 157))
        surf.blit(sec, (13, 104))
        rects = self._sidebar_conv_rects()
        mpos = pygame.mouse.get_pos()
        for i, conv in enumerate(self.conversas):
            if i >= len(rects):
                break
            r_nome, r_del = rects[i]
            ativo = i == self.conv_idx
            hover = r_nome.collidepoint(mpos)
            if ativo:
                _draw_rect_alpha(surf, (13, 56, 72), 170, r_nome.inflate(2, -2), border_radius=3)
                pygame.draw.rect(surf, (*accent, 105), r_nome.inflate(2, -2), 1, border_radius=3)
                pygame.draw.rect(surf, accent, pygame.Rect(8, r_nome.y + 6, 2, 22))
            elif hover:
                _draw_rect_alpha(surf, (20, 43, 58), 145, r_nome.inflate(2, -2), border_radius=3)

            f_use = self.fonts['sidebar_bold'] if ativo else self.fonts['sidebar']
            col = (208, 239, 246) if ativo else ((164, 196, 211) if hover else (105, 139, 158))
            if i == self.sidebar_rename_idx:
                edit_r = r_nome.inflate(-5, -6)
                _draw_rect_alpha(surf, (3, 11, 20), 245, edit_r, border_radius=2)
                pygame.draw.rect(surf, (*accent, 220), edit_r, 1, border_radius=2)
                titulo = self.rename_text + ('_' if int(self.t * 2) % 2 == 0 else '')
                max_w = edit_r.width - 8
                while f_use.size(titulo)[0] > max_w and len(titulo) > 4:
                    titulo = titulo[1:]
                txt = f_use.render(titulo, True, (235, 245, 250))
                surf.blit(txt, (edit_r.x + 5, edit_r.y + (edit_r.height - txt.get_height()) // 2))
            else:
                titulo = conv.titulo
                max_w = 166
                while f_use.size(titulo)[0] > max_w and len(titulo) > 4:
                    titulo = titulo[:-4] + '…'
                txt = f_use.render(titulo, True, col)
                surf.blit(txt, (r_nome.x + 8, r_nome.y + (r_nome.height - txt.get_height()) // 2))

            date = self.fonts['small'].render(conv.criada_em.strftime('%d/%m'), True,
                                               (76, 111, 129))
            surf.blit(date, (r_del.x - date.get_width() - 4,
                             r_nome.y + (r_nome.height - date.get_height()) // 2))
            if hover or ativo:
                del_col = (255, 94, 100) if r_del.collidepoint(mpos) else (100, 133, 150)
                del_txt = self.fonts['small'].render('×', True, del_col)
                surf.blit(del_txt, del_txt.get_rect(center=r_del.center))

        # Atalhos no rodapé permanecem nos mesmos lugares e continuam informativos.
        y_bottom = H - 48
        pygame.draw.line(surf, (23, 48, 64), (9, y_bottom), (SIDEBAR_W - 9, y_bottom), 1)
        hints = [('CTRL+F', 'SEARCH'), ('CTRL+L', 'CLEAR'), ('ESC', 'EXIT')]
        xh = 10
        for key, label in hints:
            key_img = self.fonts['status'].render(key, True, accent)
            label_img = self.fonts['status'].render(' ' + label, True, (85, 119, 138))
            surf.blit(key_img, (xh, y_bottom + 9))
            surf.blit(label_img, (xh + key_img.get_width(), y_bottom + 9))
            xh += key_img.get_width() + label_img.get_width() + 7

    def _draw_header(self, surf):
        """Cabeçalho técnico com telemetria e estado do link neural."""
        level = self.corruption_level
        accent = _lerp_col((24, 190, 244), (255, 48, 58), level)
        hr = pygame.Rect(SIDEBAR_W, 0, W - SIDEBAR_W, HEADER_H)
        header_bg = _lerp_col((6, 14, 25), (23, 6, 13), level * 0.72)
        pygame.draw.rect(surf, header_bg, hr)
        pygame.draw.line(surf, (18, 43, 60), (SIDEBAR_W, HEADER_H - 1), (W, HEADER_H - 1), 1)
        pygame.draw.line(surf, (*accent, 220), (SIDEBAR_W, 1), (W - 1, 1), 2)

        # Scanline restrita ao cabeçalho.
        sx = SIDEBAR_W + int(self.scanline.x)
        old_clip = surf.get_clip()
        surf.set_clip(hr)
        for ox, a in ((-12, 0), (-5, 32), (0, 76), (5, 32), (12, 0)):
            x = sx + ox
            if SIDEBAR_W <= x < W:
                pygame.draw.line(surf, (*accent, a), (x, 3), (x, HEADER_H - 3), 1)
        surf.set_clip(old_clip)

        f_small = self.fonts['status']
        label = f_small.render('NEURAL COMMUNICATION INTERFACE  //  SECURE CHANNEL',
                               True, (104, 151, 174))
        surf.blit(label, (SIDEBAR_W + 20, 7))
        title = self.fonts['h2'].render(self.conv.titulo, True, (225, 239, 246))
        max_title_w = W - SIDEBAR_W - 430
        title_clip = title
        if title.get_width() > max_title_w:
            raw = self.conv.titulo
            while raw and self.fonts['h2'].size(raw + '…')[0] > max_title_w:
                raw = raw[:-1]
            title_clip = self.fonts['h2'].render(raw + '…', True, (225, 239, 246))
        surf.blit(title_clip, (SIDEBAR_W + 20, 25))

        processando = self._esta_processando()
        status_col = (255, 184, 78) if processando else (39, 221, 165)
        status_txt = 'PROCESSING' if processando else 'ONLINE'
        pulse = 0.5 + 0.5 * math.sin(self.status_pulse * 1.7)
        dot_x, dot_y = W - 278, 31
        glow = pygame.Surface((22, 22), pygame.SRCALPHA)
        pygame.draw.circle(glow, (*status_col, int(22 + 38 * pulse)), (11, 11), 9)
        surf.blit(glow, (dot_x - 11, dot_y - 11))
        pygame.draw.circle(surf, status_col, (dot_x, dot_y), 4)
        status = self.fonts['status'].render(status_txt, True, status_col)
        surf.blit(status, (dot_x + 12, dot_y - status.get_height() // 2))
        if processando:
            self.thinking.draw(surf, W - 160, dot_y, col=status_col, r=2, spacing=8)

        pct = int(level * 100)
        pct_txt = self.fonts['status'].render(f'CORRUPTION {pct:02d}%', True, accent)
        surf.blit(pct_txt, (W - 150, 7))
        meter = pygame.Rect(W - 151, 47, 125, 4)
        pygame.draw.rect(surf, (22, 42, 55), meter, border_radius=2)
        if pct:
            fill = pygame.Rect(meter.x, meter.y, max(2, int(meter.width * level)), meter.height)
            pygame.draw.rect(surf, accent, fill, border_radius=2)


    def _draw_messages(self, surf):
        """Fluxo de transmissões; grade e varredura ficam atrás das mensagens."""
        area = self.msg_area
        old_clip = surf.get_clip()
        surf.set_clip(area)
        area_bg = _lerp_col((3, 9, 17), (15, 4, 10), self.corruption_level * 0.72)
        pygame.draw.rect(surf, area_bg, area)
        # Grade técnica discreta e trilhos de sinal.
        for gx in range(area.x + 18, area.right, 48):
            pygame.draw.line(surf, (7, 17, 27), (gx, area.y), (gx, area.bottom), 1)
        for gy in range(area.y + 16, area.bottom, 32):
            pygame.draw.line(surf, (7, 17, 27), (area.x, gy), (area.right, gy), 1)
        pygame.draw.line(surf, (13, 49, 66), (area.x + 7, area.y + 1),
                         (area.x + 7, area.bottom - 1), 1)
        pygame.draw.line(surf, (13, 49, 66), (area.right - 8, area.y + 1),
                         (area.right - 8, area.bottom - 1), 1)

        y = area.y + MSG_PAD_Y - int(self.scroll_y)
        processando = self._esta_processando()
        for i, rm in enumerate(self.mensagens):
            if y + rm.height < area.y - 20:
                y += rm.height + MSG_PAD_Y
                continue
            if y > area.bottom + 20:
                break
            is_last = i == len(self.mensagens) - 1
            is_thinking = is_last and rm.role == 'assistant' and processando
            self._draw_bubble(surf, rm, y, i, is_thinking)
            y += rm.height + MSG_PAD_Y
        surf.set_clip(old_clip)

        if not self.auto_scroll and self.scroll_target < self.total_msg_h - self.msg_area.height - 10:
            self._draw_scroll_to_bottom_btn(surf)

    def _draw_bubble(self, surf, rm, y_top, idx, is_thinking):
        """Cartão de transmissão técnico, mantendo posição e ações originais."""
        area = self.msg_area
        is_user = rm.role == 'user'
        pad_x = 15
        inner_w = self.BUBBLE_MAX_W - pad_x * 2
        bx = (area.right - self.BUBBLE_MAX_W - MSG_PAD_X if is_user
              else area.x + MSG_PAD_X)
        bubble_rect = pygame.Rect(bx, y_top, self.BUBBLE_MAX_W, rm.height)
        mpos = pygame.mouse.get_pos()
        hovered = bubble_rect.collidepoint(mpos)

        base = (112, 111, 245) if is_user else (23, 190, 202)
        accent = _lerp_col(base, (255, 55, 62), self.corruption_level)
        bg_base = (8, 15, 30) if is_user else (5, 17, 25)
        bg = _lerp_col(bg_base, (22, 5, 12), self.corruption_level * 0.72)
        # Sombra/fundo opaco para contraste constante sobre o grid.
        _draw_rect_alpha(surf, (0, 0, 0), 100, bubble_rect.move(0, 3), border_radius=5)
        _draw_rect_alpha(surf, bg, 246, bubble_rect, border_radius=5)
        pygame.draw.rect(surf, (*_esc(accent, 0.78 if hovered else 0.58), 235),
                         bubble_rect, 1, border_radius=5)
        pygame.draw.rect(surf, (*accent, 35),
                         pygame.Rect(bx + 1, y_top + 1, self.BUBBLE_MAX_W - 2, 24),
                         border_radius=4)
        # Barra lateral de estado e cantos técnicos.
        pygame.draw.rect(surf, (*accent, 220), pygame.Rect(bx, y_top + 7, 2, 20))
        _corner_marks(surf, accent, bubble_rect, size=9, width=1)

        label_col = accent
        label_txt = 'USER // OUTBOUND TRANSMISSION' if is_user else 'J.A.R.V.I.S. // INBOUND RESPONSE'
        f_lbl = self.fonts['label']
        txt_lbl = f_lbl.render(label_txt, True, label_col)
        dot_x, dot_y = bx + 15, y_top + 14
        pygame.draw.circle(surf, (*accent, 80), (dot_x, dot_y), 6)
        pygame.draw.circle(surf, accent, (dot_x, dot_y), 3)
        surf.blit(txt_lbl, (dot_x + 12, y_top + 7))

        hora = rm.timestamp.strftime('%H:%M:%S')
        txt_hora = self.fonts['small'].render(hora, True, (91, 125, 145))
        surf.blit(txt_hora, (bubble_rect.right - txt_hora.get_width() - pad_x, y_top + 8))
        pygame.draw.line(surf, (*accent, 72), (bx + 10, y_top + 27),
                         (bubble_rect.right - 10, y_top + 27), 1)

        ty = y_top + 34
        in_code_block = False
        code_block_y = 0
        code_block_lines = []
        rm.code_copy_btns = []

        if is_thinking:
            thinking_label = self.fonts['status'].render('PROCESSING RESPONSE', True, accent)
            surf.blit(thinking_label, (bx + pad_x, ty + 4))
            self.thinking.draw(surf, bx + self.BUBBLE_MAX_W - 62, ty + 10,
                               col=accent, r=4, spacing=13)
        else:
            for ln in rm.lines:
                kind = ln.get('kind', 'text')
                if kind == 'code_start':
                    in_code_block = True
                    code_block_y = ty
                    code_lang = ln.get('lang', '')
                    code_block_lines = []
                    head_rect = pygame.Rect(bx + pad_x - 2, ty, inner_w + 4, 22)
                    pygame.draw.rect(surf, (5, 12, 20), head_rect, border_radius=3)
                    lang_img = self.fonts['small'].render(
                        f'CODE SEGMENT  //  {code_lang or "TEXT"}', True, (101, 178, 190))
                    surf.blit(lang_img, (head_rect.x + 7, ty + 3))
                    ty += 24
                    continue
                if kind == 'code_end':
                    in_code_block = False
                    block_h = ty - code_block_y
                    code_r = pygame.Rect(bx + pad_x - 2, code_block_y, inner_w + 4, block_h)
                    pygame.draw.rect(surf, (20, 49, 61), code_r, 1, border_radius=3)
                    cbtn = pygame.Rect(code_r.right - 68, code_block_y + 1, 66, 20)
                    is_hov_cb = cbtn.collidepoint(mpos)
                    _draw_rect_alpha(surf, accent if is_hov_cb else (16, 45, 57),
                                     95 if is_hov_cb else 65, cbtn, border_radius=3)
                    ctxt = self.fonts['small'].render('COPY', True,
                                                       (187, 226, 231) if is_hov_cb else (95, 151, 164))
                    surf.blit(ctxt, ctxt.get_rect(center=cbtn.center))
                    rm.code_copy_btns.append((cbtn.move(-bx, -y_top), '\n'.join(code_block_lines)))
                    ty += 8
                    continue
                if kind == 'blank':
                    ty += ln.get('extra_top', 4)
                    continue

                ty += ln.get('extra_top', 0)
                font = ln.get('font', self.fonts['body'])
                text = ln.get('text', '')
                text_col = ln.get('color', C_WHITE)
                if kind == 'code_line':
                    code_block_lines.append(text)
                    line_rect = pygame.Rect(bx + pad_x - 2, ty, inner_w + 4,
                                            font.get_linesize() + 2)
                    pygame.draw.rect(surf, (4, 12, 19), line_rect)
                    txt_img = font.render(text, True, (166, 218, 184))
                    surf.blit(txt_img, (bx + pad_x + 4, ty + 1))
                elif kind == 'code_inline':
                    tw = min(inner_w, font.size(text)[0] + 10)
                    pygame.draw.rect(surf, (5, 15, 24),
                                     pygame.Rect(bx + pad_x - 1, ty, tw + 2,
                                                 font.get_linesize() + 1), border_radius=2)
                    txt_img = font.render(text, True, (167, 218, 189))
                    surf.blit(txt_img, (bx + pad_x + 4, ty + 1))
                elif kind == 'bullet':
                    pygame.draw.circle(surf, accent,
                                       (bx + pad_x + 4, ty + font.get_linesize() // 2), 3)
                    txt_img = font.render(text, True, (220, 234, 241))
                    surf.blit(txt_img, (bx + pad_x + ln.get('indent', 0), ty))
                elif kind == 'numbered':
                    pygame.draw.rect(surf, (*accent, 160),
                                     pygame.Rect(bx + pad_x + 2, ty + 4, 2,
                                                 max(2, font.get_linesize() - 8)))
                    txt_img = font.render(text, True, (220, 234, 241))
                    surf.blit(txt_img, (bx + pad_x + ln.get('indent', 0), ty))
                else:
                    # Corpo do texto em branco frio para legibilidade; títulos preservam acento.
                    if kind == 'text' and font == self.fonts['body']:
                        text_col = (222, 234, 242)
                    txt_img = font.render(text, True, text_col)
                    surf.blit(txt_img, (bx + pad_x + ln.get('indent', 0), ty))
                ty += font.get_linesize() + 2

        if hovered:
            ckey = f'msg_{idx}'
            flashing = ckey in self.copy_flash
            btn_w, btn_h = 76, 21
            copy_r = pygame.Rect(bubble_rect.right - btn_w - pad_x,
                                 bubble_rect.bottom - btn_h - 7, btn_w, btn_h)
            rm.copy_btn = pygame.Rect(self.BUBBLE_MAX_W - btn_w - pad_x,
                                      rm.height - btn_h - 7, btn_w, btn_h)
            col_cb = (60, 210, 155) if flashing else accent
            _draw_rect_alpha(surf, (8, 24, 31), 235, copy_r, border_radius=3)
            pygame.draw.rect(surf, (*col_cb, 205), copy_r, 1, border_radius=3)
            lbl_cp = 'COPIED' if flashing else 'COPY TEXT'
            txt_cp = self.fonts['status'].render(lbl_cp, True, col_cb)
            surf.blit(txt_cp, txt_cp.get_rect(center=copy_r.center))
            if pygame.mouse.get_pressed()[0] and copy_r.collidepoint(mpos):
                if ckey not in self.copy_flash:
                    self._copy_to_clipboard(rm.content, ckey)
        else:
            rm.copy_btn = None

    def _draw_scroll_to_bottom_btn(self, surf):
        bw, bh = 174, 30
        bx = SIDEBAR_W + (W - SIDEBAR_W - bw) // 2
        by = H - INPUT_H - bh - 9
        rect = pygame.Rect(bx, by, bw, bh)
        accent = _lerp_col(C_CYAN, (255, 55, 62), self.corruption_level)
        _draw_rect_alpha(surf, (5, 19, 29), 238, rect, border_radius=3)
        pygame.draw.rect(surf, (*accent, 190), rect, 1, border_radius=3)
        _corner_marks(surf, accent, rect, size=7, width=1)
        txt = self.fonts['status'].render('↓  SCROLL TO LATEST', True, accent)
        surf.blit(txt, txt.get_rect(center=rect.center))
        if pygame.mouse.get_pressed()[0] and rect.collidepoint(pygame.mouse.get_pos()):
            self.auto_scroll = True
            self._snap_to_bottom()

    def _draw_scrollbar(self, surf):
        area = self.msg_area
        if self.total_msg_h <= area.height:
            return
        accent = _lerp_col(C_CYAN, (255, 55, 62), self.corruption_level)
        track_w = 3
        track_x = W - track_w - 3
        track = pygame.Rect(track_x, area.y + 8, track_w, area.height - 16)
        pygame.draw.rect(surf, (15, 34, 47), track, border_radius=2)
        ratio = area.height / self.total_msg_h
        thumb_h = max(30, int(track.height * ratio))
        max_scroll = max(1, self.total_msg_h - area.height)
        thumb_y = track.y + int((self.scroll_y / max_scroll) * (track.height - thumb_h))
        thumb = pygame.Rect(track.x - 1, thumb_y, track_w + 2, thumb_h)
        pygame.draw.rect(surf, accent, thumb, border_radius=2)

    def _draw_input(self, surf):
        """Console de transmissão com texto legível e controles existentes."""
        level = self.corruption_level
        accent = _lerp_col((30, 190, 220), (255, 55, 62), level)
        ir = pygame.Rect(SIDEBAR_W, H - INPUT_H, W - SIDEBAR_W, INPUT_H)
        input_bg = _lerp_col((5, 13, 23), (20, 5, 12), level * 0.72)
        pygame.draw.rect(surf, input_bg, ir)
        pygame.draw.line(surf, (17, 47, 63), (SIDEBAR_W, ir.y), (W, ir.y), 1)
        pygame.draw.line(surf, (*accent, 135 if self.input_focused else 65),
                         (SIDEBAR_W + 13, ir.y + 2), (W - 13, ir.y + 2), 1)

        # Identificador do canal ocupa a faixa superior; caixa de texto mantém o hitbox.
        cap = self.fonts['status'].render('COMMAND UPLINK  //  TEXT INPUT BUFFER', True,
                                          (117, 169, 188))
        surf.blit(cap, (SIDEBAR_W + 15, ir.y + 6))
        hint = self.fonts['status'].render('ENTER: TRANSMIT    SHIFT+ENTER: NEW LINE', True,
                                           (77, 116, 137))
        surf.blit(hint, (SIDEBAR_W + 15, ir.y + 20))

        pad = 12
        txt_r = pygame.Rect(SIDEBAR_W + pad, ir.y + 34,
                            W - SIDEBAR_W - pad * 2 - 110, INPUT_H - 44)
        _draw_rect_alpha(surf, (2, 8, 16), 250, txt_r, border_radius=3)
        border_col = accent if self.input_focused else (31, 67, 85)
        pygame.draw.rect(surf, (*border_col, 230 if self.input_focused else 130),
                         txt_r, 1, border_radius=3)
        if self.input_focused:
            pygame.draw.line(surf, (*accent, 110), (txt_r.x + 6, txt_r.y + 2),
                             (txt_r.right - 6, txt_r.y + 2), 1)

        f_inp = self.fonts['input']
        if self.input_text:
            # Quebra linhas longas visualmente sem alterar o buffer original.
            max_text_width = txt_r.width - 18
            wrapped_lines = []
            for paragraph in self.input_text.split('\n'):
                current = ''
                for word in paragraph.split(' '):
                    candidate = word if not current else current + ' ' + word
                    if f_inp.size(candidate)[0] <= max_text_width:
                        current = candidate
                        continue
                    if current:
                        wrapped_lines.append(current)
                        current = ''
                    chunk = ''
                    for char in word:
                        if chunk and f_inp.size(chunk + char)[0] > max_text_width:
                            wrapped_lines.append(chunk)
                            chunk = char
                        else:
                            chunk += char
                    current = chunk
                wrapped_lines.append(current)
            lh = f_inp.get_linesize()
            max_lines = max(1, txt_r.height // lh)
            vis_lines = wrapped_lines[-max_lines:]
            ty = txt_r.y + max(0, (txt_r.height - len(vis_lines) * lh) // 2)
            for line in vis_lines:
                txt_img = f_inp.render(line, True, (238, 246, 250))
                surf.blit(txt_img, (txt_r.x + 9, ty))
                ty += lh
            if self.input_focused and int(self.t * 2.2) % 2 == 0:
                last_line = vis_lines[-1] if vis_lines else ''
                cx = min(txt_r.right - 8, txt_r.x + 9 + f_inp.size(last_line)[0] + 1)
                cy = min(txt_r.bottom - 4, ty - lh + 2)
                pygame.draw.line(surf, (*accent, 255), (cx, cy),
                                 (cx, min(txt_r.bottom - 3, cy + f_inp.get_height() - 2)), 2)
            count = self.fonts['status'].render(f'{len(self.input_text)}/4000', True,
                                                 (88, 124, 143))
            surf.blit(count, (txt_r.right - count.get_width() - 7,
                              txt_r.bottom - count.get_height() - 2))
        else:
            placeholder = self.fonts['placeholder'].render(
                'Escreva uma mensagem para J.A.R.V.I.S. ...', True, (115, 145, 162))
            surf.blit(placeholder, (txt_r.x + 9,
                                    txt_r.y + (txt_r.height - placeholder.get_height()) // 2))

        send_r = self._send_btn_rect()
        processando = self._esta_processando()
        is_hov = send_r.collidepoint(pygame.mouse.get_pos())
        can_send = bool(self.input_text.strip()) and not processando
        if processando:
            col_send, label = (255, 183, 76), 'BUSY'
        elif can_send:
            col_send, label = accent, 'TRANSMIT'
        else:
            col_send, label = (63, 99, 116), 'TRANSMIT'
        _draw_rect_alpha(surf, (5, 22, 32), 245, send_r, border_radius=3)
        pygame.draw.rect(surf, (*col_send, 235 if (is_hov or can_send) else 120),
                         send_r, 1, border_radius=3)
        _corner_marks(surf, col_send, send_r, size=6, width=1)
        txt_send = self.fonts['status'].render(label, True,
                                               (220, 242, 246) if can_send or processando else col_send)
        surf.blit(txt_send, txt_send.get_rect(center=send_r.center))

    def _draw_search_bar(self, surf):
        bw, bh = 470, 46
        bx = SIDEBAR_W + (W - SIDEBAR_W - bw) // 2
        by = HEADER_H + 12
        rect = pygame.Rect(bx, by, bw, bh)
        accent = _lerp_col(C_CYAN, (255, 55, 62), self.corruption_level)
        _draw_rect_alpha(surf, (4, 13, 23), 248, rect, border_radius=3)
        pygame.draw.rect(surf, (*accent, 220), rect, 1, border_radius=3)
        _corner_marks(surf, accent, rect, size=8, width=1)
        label = self.fonts['status'].render('SEARCH //', True, accent)
        surf.blit(label, (bx + 13, by + (bh - label.get_height()) // 2))
        qx = bx + 84
        query = self.fonts['input'].render(
            self.search_text + ('_' if int(self.t * 2) % 2 == 0 else ''), True, (228, 242, 247))
        surf.blit(query, (qx, by + (bh - query.get_height()) // 2))
        info = f'{self.search_cur + 1}/{len(self.search_hits)}' if self.search_hits else (
            'NO RESULTS' if self.search_text else '')
        info_img = self.fonts['status'].render(info, True, (113, 151, 169))
        surf.blit(info_img, (rect.right - info_img.get_width() - 12,
                             by + (bh - info_img.get_height()) // 2))

    def _draw_modal(self, surf):
        overlay = pygame.Surface((W, H), pygame.SRCALPHA)
        overlay.fill((0, 3, 9, 190))
        surf.blit(overlay, (0, 0))
        mw, mh = 448, 194
        mx, my = (W - mw) // 2, (H - mh) // 2
        rect = pygame.Rect(mx, my, mw, mh)
        accent = _lerp_col(C_CYAN, (255, 55, 62), self.corruption_level)
        _draw_rect_alpha(surf, (5, 15, 26), 252, rect, border_radius=4)
        pygame.draw.rect(surf, (*accent, 225), rect, 1, border_radius=4)
        _corner_marks(surf, accent, rect, size=17, width=2)
        pygame.draw.line(surf, (*accent, 100), (mx + 14, my + 42),
                         (mx + mw - 14, my + 42), 1)
        f_title = self.fonts['h2']
        f_body = self.fonts['body']
        title = self.modal.get('titulo', '')
        message = self.modal.get('msg', '')
        top = self.fonts['status'].render('SYSTEM CONFIRMATION // ACTION REQUIRED', True, accent)
        surf.blit(top, (mx + 18, my + 13))
        title_img = f_title.render(title, True, (229, 240, 246))
        surf.blit(title_img, (mx + 20, my + 57))
        msg_img = f_body.render(message, True, (155, 181, 195))
        surf.blit(msg_img, (mx + 20, my + 91))
        ok_r = self._modal_btn_rect('ok')
        can_r = self._modal_btn_rect('cancel')
        for rect_btn, label, col in (
            (ok_r, self.modal.get('btn_ok', 'OK'), (255, 83, 88)),
            (can_r, self.modal.get('btn_cancel', 'Não'), (104, 157, 178)),
        ):
            hover = rect_btn.collidepoint(pygame.mouse.get_pos())
            _draw_rect_alpha(surf, (7, 22, 33), 245, rect_btn, border_radius=3)
            pygame.draw.rect(surf, (*col, 230 if hover else 140), rect_btn, 1, border_radius=3)
            txt = self.fonts['sidebar_bold'].render(label.upper(), True,
                                                     (228, 241, 245) if hover else col)
            surf.blit(txt, txt.get_rect(center=rect_btn.center))

def main():
    global RODANDO, FORCAR_ESTADO, MODO_ENTRADA, TEXTO_DIGITADO, TEXTO_USUARIO
    global PROCESSANDO_REQ, MODO_CHAT

    pygame.init()
    pygame.mixer.init()
    pygame.mixer.set_num_channels(32)
    # Solicita OpenGL 3.3 Core, exigido pelos shaders do HUD Corrompido original.
    try:
        pygame.display.gl_set_attribute(pygame.GL_CONTEXT_MAJOR_VERSION, 3)
        pygame.display.gl_set_attribute(pygame.GL_CONTEXT_MINOR_VERSION, 3)
        pygame.display.gl_set_attribute(pygame.GL_CONTEXT_PROFILE_MASK, pygame.GL_CONTEXT_PROFILE_CORE)
        pygame.display.gl_set_attribute(pygame.GL_DOUBLEBUFFER, 1)
        pygame.display.gl_set_attribute(pygame.GL_DEPTH_SIZE, 24)
    except Exception:
        pass
    tela = pygame.display.set_mode((LARGURA, ALTURA), pygame.OPENGL | pygame.DOUBLEBUF | pygame.RESIZABLE)
    pygame.display.set_caption("J.A.R.V.I.S. // CORRUPTED NEURAL HUD")
    relogio = pygame.time.Clock()
    hud = HUD(tela)
    global _ANIM_REF
    _ANIM_REF = hud
    chat_surface = pygame.Surface((LARGURA, ALTURA), pygame.SRCALPHA, 32)

    chat = ChatJarvis(
        tela=chat_surface,
        historico_global=historico,
        fn_processar=processar_requisicao_chat,
        fn_processando=lambda: PROCESSANDO_REQ,
        fn_salvar=salvar_memoria,
        fn_corrupcao=hud.register_message_corruption,
    )

    threading.Thread(target=loop_modo_mao, daemon=True).start()
    teclas_estado = {
        pygame.K_1: "AGUARDANDO",
        pygame.K_2: "OUVINDO",
        pygame.K_3: "PROCESSANDO",
        pygame.K_4: "FALANDO",
    }

    while RODANDO:
        dt = min(relogio.tick(FPS) / 1000.0, 0.05)
        mouse_click = pygame.mouse.get_pressed()[0]
        mouse_pos_real = pygame.mouse.get_pos()
        janela_w, janela_h = pygame.display.get_window_size()
        mouse_pos = (int(mouse_pos_real[0] * LARGURA / max(1, janela_w)),
                     int(mouse_pos_real[1] * ALTURA / max(1, janela_h)))

        for ev in pygame.event.get():
            if ev.type == pygame.MOUSEMOTION:
                hud.set_cursor(ev.pos)
            if ev.type == pygame.QUIT:
                RODANDO = False
                continue

            if MODO_CHAT:
                if ev.type == pygame.KEYDOWN:
                    if ev.key == pygame.K_F1 and not PROCESSANDO_REQ:
                        chat._send_voice()
                        continue
                    if ev.key == pygame.K_F11:
                        pygame.display.toggle_fullscreen()
                        continue
                    if ev.key == pygame.K_g:
                        hud.glow = not hud.glow
                        continue
                    if ev.key == pygame.K_F4:
                        hud.set_mode(1)
                        continue
                    if ev.key == pygame.K_F5:
                        hud.set_mode(2)
                        continue
                    if ev.key == pygame.K_F6:
                        hud.set_mode(3)
                        continue
                    if ev.key == pygame.K_SPACE and (ev.mod & pygame.KMOD_CTRL):
                        hud.toggle_corruption()
                        continue
                    if ev.key == pygame.K_r and (ev.mod & pygame.KMOD_CTRL):
                        hud.reset_corruption()
                        continue

                resultado_evento = chat.processar_evento(ev)
                if resultado_evento == "fechar":
                    MODO_CHAT = False
                    pygame.key.stop_text_input()
                    chat._salvar_conversas()
                continue

            if ev.type == pygame.MOUSEWHEEL:
                rect_jarvis = pygame.Rect(LARGURA - 30 - 460, 570, 460, 140)
                rect_usuario = pygame.Rect(30, 570, 460, 140)
                if rect_jarvis.collidepoint(mouse_pos):
                    hud.scroll_jarvis = max(0, hud.scroll_jarvis - ev.y * 2)
                if rect_usuario.collidepoint(mouse_pos):
                    hud.scroll_usuario = max(0, hud.scroll_usuario - ev.y * 2)

            elif ev.type == pygame.KEYDOWN:
                if ev.key == pygame.K_F3:
                    MODO_CHAT = True
                    MODO_ENTRADA = "NENHUM"
                    pygame.key.start_text_input()
                    continue

                elif ev.key == pygame.K_ESCAPE:
                    if MODO_ENTRADA == "TEXTO":
                        MODO_ENTRADA = "NENHUM"
                        TEXTO_DIGITADO = ""
                    else:
                        RODANDO = False

                elif ev.key == pygame.K_F1 and not PROCESSANDO_REQ:
                    MODO_ENTRADA = "VOZ"
                    threading.Thread(
                        target=processar_requisicao,
                        args=("VOZ",),
                        daemon=True,
                    ).start()

                elif ev.key == pygame.K_F2 and not PROCESSANDO_REQ:
                    MODO_ENTRADA = "TEXTO"
                    TEXTO_DIGITADO = ""
                    TEXTO_USUARIO = ""
                    hud.scroll_usuario = 0

                elif MODO_ENTRADA == "TEXTO":
                    if ev.key in (pygame.K_RETURN, pygame.K_KP_ENTER):
                        if ev.mod & pygame.KMOD_SHIFT:
                            TEXTO_DIGITADO += "\n"
                        elif TEXTO_DIGITADO.strip():
                            mensagem = TEXTO_DIGITADO.strip()
                            TEXTO_DIGITADO = ""
                            MODO_ENTRADA = "NENHUM"
                            threading.Thread(
                                target=processar_requisicao,
                                args=("TEXTO", mensagem),
                                daemon=True,
                            ).start()
                            hud.scroll_jarvis = 0
                    elif ev.key == pygame.K_BACKSPACE:
                        TEXTO_DIGITADO = TEXTO_DIGITADO[:-1]
                    elif ev.unicode.isprintable():
                        TEXTO_DIGITADO += ev.unicode

                elif ev.key == pygame.K_F11:
                    pygame.display.toggle_fullscreen()
                elif ev.key == pygame.K_g:
                    hud.glow = not hud.glow
                elif ev.key == pygame.K_SPACE:
                    hud.toggle_corruption()
                elif ev.key == pygame.K_r:
                    hud.reset_corruption()
                elif ev.key == pygame.K_F4:
                    hud.set_mode(1)
                elif ev.key == pygame.K_F5:
                    hud.set_mode(2)
                elif ev.key == pygame.K_F6:
                    hud.set_mode(3)
                elif ev.key == pygame.K_0:
                    FORCAR_ESTADO = None
                elif ev.key in teclas_estado:
                    FORCAR_ESTADO = teclas_estado[ev.key]

        estado = FORCAR_ESTADO or ESTADO_ATUAL
        if estado not in CORES_ESTADO:
            estado = "AGUARDANDO"
        if MODO_ENTRADA == "TEXTO":
            TEXTO_USUARIO = TEXTO_DIGITADO

        hud.fps = int(relogio.get_fps())
        hud.atualizar(dt, estado)

        if MODO_CHAT:
            chat.atualizar(dt)
            chat.set_corruption_level(hud.anim.corruption_level)
            chat.desenhar()
            hud.present_surface(chat_surface)
        else:
            rect_voz, rect_txt, botao_copiar = hud.desenhar(estado, TEXTO_USUARIO, TEXTO_JARVIS)
            if mouse_click and not PROCESSANDO_REQ:
                if rect_voz.collidepoint(mouse_pos) and MODO_ENTRADA != "VOZ":
                    MODO_ENTRADA = "VOZ"
                    threading.Thread(target=processar_requisicao, args=("VOZ",), daemon=True).start()
                    hud.scroll_jarvis = 0
                elif rect_txt.collidepoint(mouse_pos) and MODO_ENTRADA != "TEXTO":
                    MODO_ENTRADA = "TEXTO"
                    TEXTO_DIGITADO = ""
                    TEXTO_USUARIO = ""
                    hud.scroll_usuario = 0
                    pygame.time.wait(150)
                elif botao_copiar.collidepoint(mouse_pos) and TEXTO_JARVIS:
                    abrir_janela_copia(TEXTO_JARVIS)
                    pygame.time.wait(200)

        pygame.display.flip()

    pygame.key.stop_text_input()
    chat._salvar_conversas()
    hud.cleanup()
    pygame.quit()
    if os.path.exists("input.wav"):
        os.remove("input.wav")
    salvar_memoria()
    sys.exit()

if __name__ == "__main__":

        main()
