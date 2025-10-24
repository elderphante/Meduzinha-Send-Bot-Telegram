#!/usr/bin/env python3
# coding: utf-8
"""
send_final.py - Versão Consolidada e Otimizada

Este script representa a culminação da evolução das versões 0.0.0 a 0.0.3,
incorporando as melhores práticas e funcionalidades desenvolvidas ao longo do tempo.

PRINCIPAIS CARACTERÍSTICAS:
- Estrutura Modular: Código organizado em funções para facilitar a manutenção.
- Configuração Centralizada: Utiliza 'send_config.json' para todos os parâmetros.
- Persistência Robusta: Salva o progresso em 'progress.json' para retomada segura.
- Logs Detalhados: Múltiplos arquivos de log para auditoria completa (transferência, reinicialização, etc.).
- Comportamento Adaptativo: Alterna entre modos normal e "humanizado" para evitar bloqueios.
- Detecção Semântica de Erros: Identifica respostas de erro do bot (ex: "arquivo não encontrado")
  para evitar retentativas desnecessárias.
- Verificação por File ID: Garante com 100% de certeza que o arquivo foi transferido corretamente.
- Modos de Operação: Permite execução padrão ou reprocessamento apenas de itens que falharam.
- Auto-Recuperação: Capacidade de se reiniciar automaticamente após erros críticos como FloodWait.

send_processos_implementados.py - Versão com lógica anti-loop e verificação única.

Este script implementa as seguintes melhorias:
- PROCESSO 1: Detecção específica da mensagem de erro "não encontrei nenhum arquivo com esse ID"
  para pular imediatamente para o próximo item.
- PROCESSO 2: O script já carrega a lista de arquivos disponíveis no início, garantindo
  que, após uma falha, ele sempre avance para o próximo número VÁLIDO da lista,
  evitando loops em números inexistentes.
- VERIFICAÇÃO ÚNICA: O número de tentativas para a verificação pós-envio foi
  reduzido para apenas UMA, tornando o processo mais rápido.
"""

import os
import sys
import json
import time
import random
import socket
import datetime
import re
from typing import Optional, List, Any

# Bloco de segurança para garantir que a biblioteca Pyrogram está instalada.
try:
    from pyrogram import Client, enums, errors
    from pyrogram.types import Message
except ImportError:
    print("[ERRO CRÍTICO] A biblioteca Pyrogram não foi encontrada. Por favor, instale-a com: pip install pyrogram tgcrypto")
    sys.exit(1)

# --- Constantes de Arquivos ---
# A evolução para múltiplos arquivos (v0.0.3) permitiu uma organização muito superior.
CONFIG_FILE = "send_config.json"
PROGRESS_FILE = "progress.json"
TRANSFER_LOG = "transferencia_log.txt"
RESTART_JSON = "reinicializacao_log.json"
RESTART_TXT = "reinicializacao_log.txt"
SESSION_NAME = "user_session"
AVAILABLE_FILES_CATALOG = "arquivos_disponiveis.txt"
REPROCESS_LOG = "reprocessamento_log.txt"

# --- Funções Utilitárias (Log e Configuração) ---
# (Nenhuma alteração nesta seção)

def now_ts() -> str:
    """Retorna o timestamp atual formatado para logs."""
    return datetime.datetime.now().strftime("[%Y-%m-%d %H:%M:%S]")

def write_log(log_file: str, message: str):
    """
    Escreve uma mensagem no arquivo de log especificado.
    Esta função foi introduzida na v0.0.2 para criar um registro auditável.
    """
    log_entry = f"{now_ts()} {message}"
    # Imprime no console apenas os logs de transferência para feedback em tempo real.
    if log_file == TRANSFER_LOG:
        print(log_entry)
    with open(log_file, "a", encoding="utf-8") as f:
        f.write(log_entry + "\n")

def save_progress(last_number: int):
    """
    Salva o último número processado. Funcionalidade essencial desde a v0.0.0.
    """
    with open(PROGRESS_FILE, "w", encoding="utf-8") as f:
        json.dump({"last_number_processed": last_number}, f)

def append_restart_log(entry: str):
    """Registra um evento de reinicialização em formatos JSON e TXT para análise."""
    log_data = {"events": []}
    if os.path.exists(RESTART_JSON):
        try:
            with open(RESTART_JSON, "r", encoding="utf-8") as f:
                log_data = json.load(f)
        except json.JSONDecodeError:
            log_data = {"events": []}
    log_data.setdefault("events", []).append({"timestamp": datetime.datetime.now().isoformat(), "event": entry})
    with open(RESTART_JSON, "w", encoding="utf-8") as f:
        json.dump(log_data, f, indent=2, ensure_ascii=False)
    with open(RESTART_TXT, "a", encoding="utf-8") as f:
        f.write(f"{now_ts()} {entry}\n")

def load_restart_count() -> int:
    """Conta quantas vezes o script foi reiniciado para ativar o modo de penalidade se necessário."""
    if not os.path.exists(RESTART_JSON): return 0
    try:
        with open(RESTART_JSON, "r", encoding="utf-8") as f: data = json.load(f)
        return len(data.get("events", []))
    except (json.JSONDecodeError, FileNotFoundError): return 0

def save_config(cfg: dict):
    """Salva o dicionário de configuração no arquivo JSON."""
    with open(CONFIG_FILE, "w", encoding="utf-8") as f: json.dump(cfg, f, indent=4, ensure_ascii=False)

def load_config() -> dict:
    """Carrega a configuração do arquivo JSON. Se não existir, retorna um dicionário vazio."""
    if not os.path.exists(CONFIG_FILE): return {}
    try:
        with open(CONFIG_FILE, "r", encoding="utf-8") as f: return json.load(f)
    except (json.JSONDecodeError, FileNotFoundError): return {}

def load_progress() -> dict:
    """Carrega o progresso salvo."""
    if not os.path.exists(PROGRESS_FILE): return {}
    try:
        with open(PROGRESS_FILE, "r", encoding="utf-8") as f: return json.load(f)
    except (json.JSONDecodeError, FileNotFoundError): return {}

def read_transfer_status(number: int) -> Optional[str]:
    """Lê o log de transferência para verificar se um número já foi processado com sucesso."""
    if not os.path.exists(TRANSFER_LOG): return None
    needle = str(number)
    try:
        with open(TRANSFER_LOG, "r", encoding="utf-8") as f: lines = f.readlines()
        for line in reversed(lines):
            if needle in line and "Iniciando processamento" not in line:
                low_line = line.lower()
                if "sucesso" in low_line: return "sucesso"
                if "fracasso" in low_line or "falha" in low_line: return "fracasso"
    except IOError: return None
    return None

def load_available_files(filename: str) -> List[int]:
    """
    Carrega a lista de números válidos a partir do catálogo.
    A extração do número é feita via regex para funcionar com o formato '12345 | ...'
    """
    if not os.path.exists(filename):
        write_log(TRANSFER_LOG, f"[ERRO CRÍTICO] O arquivo de catálogo '{filename}' não foi encontrado.")
        return []
    numbers = set()
    try:
        with open(filename, "r", encoding="utf-8") as f:
            for line in f:
                # Usa regex para encontrar o primeiro conjunto de dígitos no início da linha.
                match = re.search(r'^\s*(\d+)', line)
                if match: numbers.add(int(match.group(1)))
    except IOError as e:
        write_log(TRANSFER_LOG, f"[ERRO CRÍTICO] Falha ao ler o arquivo de catálogo '{filename}': {e}")
        return []
    sorted_numbers = sorted(list(numbers))
    write_log(TRANSFER_LOG, f"[INFO] Catálogo '{filename}' carregado com {len(sorted_numbers)} itens únicos.")
    return sorted_numbers

def load_failed_from_log(filename: str) -> List[int]:
    """
    Lê o log principal e extrai todos os números que falharam para o modo de reprocessamento.
    Esta é a base do "Modo 2" de operação.
    """
    if not os.path.exists(filename):
        write_log(TRANSFER_LOG, f"[AVISO] O arquivo de log '{filename}' não foi encontrado.")
        return []
    failed_numbers = set()
    try:
        with open(filename, "r", encoding="utf-8") as f: lines = f.readlines()
        for line in lines:
            low_line = line.lower()
            if "fracasso" in low_line or "falha" in low_line:
                match = re.search(r'(\d+)\s*-\s*(fracasso|falha)', low_line)
                if match:
                    num = int(match.group(1))
                    if read_transfer_status(num) != "sucesso": failed_numbers.add(num)
    except IOError as e:
        write_log(TRANSFER_LOG, f"[ERRO CRÍTICO] Falha ao ler o arquivo de log '{filename}': {e}")
        return []
    sorted_failures = sorted(list(failed_numbers))
    write_log(TRANSFER_LOG, f"[INFO] Encontrados {len(sorted_failures)} itens únicos com falha no log para reprocessar.")
    return sorted_failures

# --- Funções de Interação com o Telegram ---

def fetch_history(client: Client, chat_id: Any, limit: int = 30) -> List[Message]:
    """Abstrai a busca do histórico de chat para simplificar o código principal."""
    try:
        return list(client.get_chat_history(chat_id, limit=limit))
    except Exception as e:
        write_log(TRANSFER_LOG, f"[ERRO] Não foi possível buscar o histórico do chat {chat_id}: {e}")
        return []

def message_contains_file(msg: Message) -> bool:
    """Verifica se uma mensagem contém qualquer tipo de mídia transferível."""
    return any([msg.document, msg.photo, msg.video, msg.audio, msg.voice])

def extract_file_ids(msg: Message) -> List[str]:
    """
    Extrai o file_id de uma mensagem. Essencial para a verificação robusta.
    """
    ids = []
    if msg.document: ids.append(msg.document.file_id)
    if msg.video: ids.append(msg.video.file_id)
    if msg.audio: ids.append(msg.audio.file_id)
    if msg.voice: ids.append(msg.voice.file_id)
    if msg.photo: ids.append(msg.photo.file_id)
    return ids

def verify_in_target_channel(client: Client, target_chat_id: Any, source_message: Message, lookback: int = 60) -> bool:
    """
    A função de verificação mais avançada. Compara o file_id do arquivo de origem
    com os file_ids dos arquivos recentes no canal de destino.
    """
    source_file_ids = extract_file_ids(source_message)
    if not source_file_ids: return False
    try:
        history = fetch_history(client, target_chat_id, limit=lookback)
        for msg in history:
            target_file_ids = extract_file_ids(msg)
            if any(fid in target_file_ids for fid in source_file_ids): return True
    except Exception as e:
        write_log(TRANSFER_LOG, f"[ERRO] Falha ao verificar o canal de destino: {e}")
    return False

def do_restart():
    """Executa o mecanismo de auto-reinicialização."""
    append_restart_log("Auto-reinicialização solicitada")
    python_executable = sys.executable
    os.execv(python_executable, [python_executable] + sys.argv)

def start_client(cfg: dict) -> Optional[Client]:
    """Inicializa e conecta o cliente Pyrogram."""
    api_id, api_hash = cfg.get("api_id"), cfg.get("api_hash")
    if not all([api_id, api_hash]):
        write_log(TRANSFER_LOG, "[ERRO FATAL] 'api_id' e 'api_hash' não encontrados na configuração.")
        return None
    try:
        client = Client(SESSION_NAME, api_id=api_id, api_hash=api_hash)
        client.start()
        write_log(TRANSFER_LOG, "[INFO] Cliente Pyrogram iniciado com sucesso.")
        return client
    except (errors.AuthKeyUnregistered, errors.UserDeactivated, errors.AuthKeyDuplicated) as e:
        write_log(TRANSFER_LOG, f"[ERRO FATAL] Sessão inválida: {e}. Remova '{SESSION_NAME}.session' e tente de novo.")
    except Exception as e:
        write_log(TRANSFER_LOG, f"[ERRO FATAL] Não foi possível iniciar o Pyrogram: {e}")
    return None

# --- Lógica de Processamento Principal ---

def process_single_number(client: Client, current_number: int, cfg: dict, log_file_to_use: str):
    """
    Esta função contém o fluxo de trabalho para processar um único número,
    desde o pedido até a verificação final.
    """
    source_bot = cfg["source_bot"]
    target_channel = int(cfg["target_channel"]) if str(cfg["target_channel"]).lstrip('-').isdigit() else cfg["target_channel"]
    humanized_mode = bool(cfg.get("humanized", True))

    if cfg.get("penalty_mode_requests_left", 0) > 0: humanized_mode = True

    write_log(TRANSFER_LOG, f"{current_number} - Iniciando processamento (Modo Humanizado: {humanized_mode})")

    # ##################################################################
    # INÍCIO DA MODIFICAÇÃO: LÓGICA DE ESPERA E ANÁLISE DE RESPOSTA
    # ##################################################################
    # A lógica anterior baseada em timeout e retentativas foi substituída
    # por um sistema de espera contínua que analisa as respostas do bot.
    
    # --- ETAPA 1: Obter o arquivo e a confirmação do bot (com espera "infinita") ---
    if humanized_mode:
        client.send_chat_action(source_bot, enums.ChatAction.TYPING)
        time.sleep(random.uniform(3, 6))
    else:
        time.sleep(random.uniform(1, 2))

    sent_msg = client.send_message(source_bot, str(current_number))
    write_log(TRANSFER_LOG, f"[{current_number}] Pedido enviado. Aguardando resposta do bot (o script ficará pausado aqui se necessário)...")

    response_msg = None
    confirmation_received = False
    
    # Inicia um loop de espera que só termina quando uma resposta definitiva é recebida.
    # Isso faz com que o script "pause" se o bot demorar para responder, como solicitado.
    while True:
        # Busca as últimas mensagens no chat do bot.
        for m in fetch_history(client, source_bot, limit=10):
            # Ignora mensagens antigas, anteriores ao nosso pedido.
            if m.date < sent_msg.date:
                continue

            # Verifica se a mensagem é de texto para analisar o conteúdo.
            if m.text:
                text_content = m.text.lower() # Normaliza para minúsculas

                # VERIFICAÇÃO CRÍTICA: O bot foi banido por copyright.
                if "this bot is unavailable due to copyright infringement" in text_content:
                    write_log(TRANSFER_LOG, f"[CRÍTICO] O bot {source_bot} foi desativado por violação de direitos autorais. O script será encerrado.")
                    write_log(log_file_to_use, f"{current_number} - FALHA CRÍTICA (Bot Banido)")
                    save_progress(current_number - 1) # Salva o progresso antes de sair
                    sys.exit(1) # Interrompe o script completamente.

                # VERIFICAÇÃO DE ARQUIVO INEXISTENTE: O bot informa que o ID não foi encontrado.
                if "desculpe, não encontrei nenhum arquivo com esse id" in text_content:
                    write_log(TRANSFER_LOG, f"[{current_number}] Bot respondeu que o arquivo não existe: 'Desculpe, não encontrei...'.")
                    write_log(log_file_to_use, f"{current_number} - Fracasso (Arquivo Inexistente no bot)")
                    save_progress(current_number)
                    return # Sai da função para processar o próximo número.

                # VERIFICAÇÃO DE SUCESSO: O bot envia a mensagem de confirmação de texto.
                if "aqui está o arquivo solicitado" in text_content:
                    confirmation_received = True

            # VERIFICAÇÃO DE ARQUIVO: A mensagem contém um arquivo para transferir.
            if message_contains_file(m):
                response_msg = m # Armazena a mensagem com o arquivo.

        # CONDIÇÃO DE SAÍDA DO LOOP: Prossegue apenas se o arquivo E a confirmação de texto foram recebidos.
        if response_msg and confirmation_received:
            write_log(TRANSFER_LOG, f"[{current_number}] Resposta do bot (arquivo + confirmação de texto) recebida com sucesso.")
            break # Sai do loop de espera para iniciar a transferência.

        # Pausa para não sobrecarregar a API do Telegram. O script fica "pausado" aqui, aguardando.
        time.sleep(2)
    # ##################################################################
    # FIM DA MODIFICAÇÃO
    # ##################################################################

    # --- ETAPA 2: Enviar e Verificar ---
    if not response_msg:
        # Este bloco teoricamente não deve ser alcançado com a nova lógica, mas é mantido como segurança.
        write_log(TRANSFER_LOG, f"[ERRO INESPERADO] Saiu do loop de espera sem uma mensagem de arquivo para {current_number}.")
        return

    # --- ETAPA 2: Enviar e Verificar (com tentativa única) ---
    write_log(TRANSFER_LOG, f"[{current_number}] Enviando arquivo para o canal de destino...")
    try:
        # copy_message é preferível, pois não mostra a origem da mensagem.
        client.copy_message(chat_id=target_channel, from_chat_id=source_bot, message_id=response_msg.id)
    except Exception:
        write_log(TRANSFER_LOG, f"[AVISO] Falha ao copiar {current_number}. Tentando encaminhar.")
        client.forward_messages(chat_id=target_channel, from_chat_id=source_bot, message_ids=response_msg.id)
    
    write_log(TRANSFER_LOG, f"[{current_number}] Arquivo enviado. Iniciando verificação única...")

    # ##################################################################
    # INÍCIO DA MODIFICAÇÃO: VERIFICAÇÃO ÚNICA
    # ##################################################################
    max_verification_retries = 1 # Define o número de tentativas de verificação para n vezes. Recomendado deixar no mínimo '1' uma vez. Em '0' zero é possivel que o arquivo não será transferido. Quanto maior for o número de tentativas, mais lento será o processamento do script e mais demoradodo será a excução do script. 
    verification_failures = 0
    verified = False
    
    while verification_failures < max_verification_retries:
        time.sleep(5) # Pausa para dar tempo do arquivo aparecer no canal
        if verify_in_target_channel(client, target_channel, response_msg):
            write_log(log_file_to_use, f"{current_number} - Sucesso (Verificado no canal de destino)")
            save_progress(current_number)
            
            # Lógica do modo de penalidade: reduz o contador a cada sucesso.
            if cfg.get("penalty_mode_requests_left", 0) > 0:
                cfg["penalty_mode_requests_left"] -= 1
                if cfg["penalty_mode_requests_left"] <= 0: write_log(TRANSFER_LOG, "[INFO] Período de penalidade finalizado.")
                save_config(cfg)
            
            verified = True
            break # Sai do loop em caso de sucesso
        else:
            verification_failures += 1
            write_log(TRANSFER_LOG, f"[AVISO] Falha na verificação para {current_number}. Tentativa {verification_failures}/{max_verification_retries}.")
    
    if not verified:
        write_log(TRANSFER_LOG, f"[CRÍTICO] Item {current_number} falhou na verificação {max_verification_retries} vez(es). Será ignorado.")
        write_log(log_file_to_use, f"{current_number} - Ignorado (Após {max_verification_retries} falha(s) de verificação no canal)")
        save_progress(current_number)
    # ##################################################################
    # FIM DA MODIFICAÇÃO: VERIFICAÇÃO ÚNICA
    # ##################################################################


def process_numbers_wrapper(client: Client, numbers_to_process: List[int], cfg: dict, is_reprocessing: bool):
    """
    Wrapper que gerencia o loop principal, tratando exceções globais como
    FloodWait, erros de rede e interrupção do usuário (Ctrl+C).
    """
    log_file_to_use = REPROCESS_LOG if is_reprocessing else TRANSFER_LOG
    if is_reprocessing and os.path.exists(REPROCESS_LOG): os.remove(REPROCESS_LOG)

    # ######################################################################
    # NOTA SOBRE O PROCESSO 2:
    # A lógica anti-loop já está implementada aqui. A lista 'numbers_to_process'
    # contém APENAS números que existem no 'arquivos_disponiveis.txt'.
    # Este loop 'for' itera sobre essa lista. Se o processamento de um
    # número falhar (por qualquer motivo, incluindo timeout ou falha na
    # verificação), a função 'process_single_number' termina, e o loop
    # automaticamente avança para o PRÓXIMO NÚMERO VÁLIDO da lista.
    # ######################################################################
    for current_number in numbers_to_process:
        # Verifica o status antes de entrar no loop de retentativa.
        if not is_reprocessing and read_transfer_status(current_number) == "sucesso":
            write_log(TRANSFER_LOG, f"{current_number} - Já consta como 'Sucesso' no log. Pulando.")
            continue

        # ##################################################################
        # INÍCIO DA MODIFICAÇÃO: Loop de retentativa para falhas de rede.
        # ##################################################################
        # Foi adicionado um loop 'while' para garantir que, em caso de erro de rede,
        # o script tente processar o MESMO número novamente após um tempo de espera,
        # em vez de simplesmente pular para o próximo.
        network_retry_successful = False
        while not network_retry_successful:
            try:
                # Chama a função principal de processamento.
                process_single_number(client, current_number, cfg, log_file_to_use)
                
                # Se a função acima for concluída sem erros, o flag é definido como True
                # para sair do loop 'while' e avançar para o próximo número.
                network_retry_successful = True

            # NOVA FUNCIONALIDADE: Tratamento de erro de rede com nova tentativa.
            except (errors.RPCError, ConnectionError, TimeoutError, socket.gaierror) as e:
                wait_time = 4 * 60  # 4 minutos
                write_log(TRANSFER_LOG, f"[ERRO DE REDE] {type(e).__name__}: {e}. O script fará uma nova tentativa para o número {current_number} em 4 minutos.")
                time.sleep(wait_time)
                # O loop 'while' irá repetir a tentativa para o mesmo 'current_number'
                # porque 'network_retry_successful' permanece 'False'.

            # As lógicas de exceção abaixo foram mantidas como no original.
            except errors.FloodWait as e:
                wait_time = e.value + 15
                write_log(TRANSFER_LOG, f"[FLOODWAIT] Bloqueio de {e.value}s detectado. Aguardando {wait_time}s e reiniciando.")
                append_restart_log(f"FloodWait de {e.value}s no item {current_number}")
                save_progress(current_number - 1)
                
                if load_restart_count() < 3:
                    time.sleep(wait_time)
                    do_restart()
                else:
                    write_log(TRANSFER_LOG, "[CRÍTICO] Múltiplos reinícios. Ativando modo penalidade.")
                    cfg["penalty_mode_requests_left"] = 100
                    cfg["humanized"] = True
                    save_config(cfg)
                    time.sleep(wait_time)
                    do_restart()
            except KeyboardInterrupt:
                write_log(TRANSFER_LOG, "[SISTEMA] Interrupção pelo usuário. Progresso salvo. Encerrando.")
                save_progress(current_number - 1)
                return
            except Exception as e:
                write_log(TRANSFER_LOG, f"[ERRO INESPERADO] {type(e).__name__}: {e}. Aguardando 20s e pulando para o próximo número.")
                time.sleep(20)
                # Para um erro inesperado, quebramos o loop 'while' para não ficar preso.
                network_retry_successful = True
        # ##################################################################
        # FIM DA MODIFICAÇÃO
        # ##################################################################


# --- Lógica de Inicialização ---
def main():
    """
    Ponto de entrada do script. Lida com a configuração inicial,
    a escolha do modo de operação e orquestra o processo.
    """
    cfg = load_config()
    
    print("-" * 50)
    print(" Script de Transferência - vMod (Processos Implementados)")
    print("-" * 50)

    if not cfg:
        print("\n[SISTEMA] Nenhuma configuração encontrada. Vamos criar uma nova.")
        cfg = {}
        cfg["api_id"] = input("Digite seu API_ID: ").strip()
        cfg["api_hash"] = input("Digite seu API_HASH: ").strip()
        cfg["source_bot"] = input("Digite o @username do bot de origem (ex: @MeuBot): ").strip()
        cfg["target_channel"] = input("Digite o ID do seu canal de destino (ex: -100123456789): ").strip()
        cfg["start_num"] = int(input("Digite o número inicial do intervalo: ").strip())
        cfg["end_num"] = int(input("Digite o número final do intervalo: ").strip())
        cfg["max_retries"] = int(input("Número máximo de tentativas POR RESPOSTA DO BOT [padrão 3]: ").strip() or 3)
        human_input = input("Ativar modo humanizado? (s/n) [padrão 's']: ").strip().lower() or "s"
        cfg["humanized"] = human_input in ("s", "sim", "y", "yes")
        save_config(cfg)
        print("[SISTEMA] Configuração salva em send_config.json")

    print("\n[SISTEMA] Escolha o modo de operação:")
    print("  1. Procedimento Padrão (processa o intervalo definido)")
    print("  2. Varredura de Falhas (reprocessa apenas o que falhou anteriormente)")
    
    choice = input("Digite sua escolha (1 ou 2): ").strip()

    all_available_numbers = load_available_files(AVAILABLE_FILES_CATALOG)
    if not all_available_numbers: return

    numbers_to_process = []
    is_reprocessing = False

    if choice == '1':
        start_num = int(cfg["start_num"])
        end_num = int(cfg["end_num"])
        prog = load_progress()
        last_num = prog.get("last_number_processed", start_num - 1)
        
        # ######################################################################
        # NOTA SOBRE O PROCESSO 2:
        # A lógica anti-loop começa aqui. A lista 'numbers_to_process' é criada
        # contendo SOMENTE os números que existem no 'arquivos_disponiveis.txt'
        # e que estão dentro do intervalo que você quer processar.
        # ######################################################################
        numbers_to_process = [num for num in all_available_numbers if start_num <= num <= end_num and num > last_num]

        if not numbers_to_process:
            write_log(TRANSFER_LOG, "[INFO] Nenhum item novo para processar no intervalo definido. Tudo atualizado.")
            return
    elif choice == '2':
        is_reprocessing = True
        numbers_to_process = load_failed_from_log(TRANSFER_LOG)
        if not numbers_to_process:
            write_log(TRANSFER_LOG, "[INFO] Nenhum item com falha encontrado no log para reprocessar.")
            return
    else:
        print("[ERRO] Opção inválida."); return

    client = start_client(cfg)
    if not client: return
    
    try:
        process_numbers_wrapper(client, numbers_to_process, cfg, is_reprocessing)
        write_log(TRANSFER_LOG, "[INFO] Processamento concluído.")
    finally:
        if client and client.is_connected:
            client.stop()
            write_log(TRANSFER_LOG, "[INFO] Cliente Pyrogram finalizado.")

if __name__ == "__main__":
    main()
